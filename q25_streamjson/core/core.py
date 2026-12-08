"""流式数字数组读取。

切块可能落在负号、小数点、指数标记的任意位置。本实现是一台字节级
状态机：每个输入字节只被处理一次（扫描计数恒等于输入总长度），切块
只改变状态在块间停留的位置，不改变定稿结果，因此任意切分与一次性
喂入完全等价。

未定稿缓冲有界：数字 token 的原始字节最多保留 ``_FOLD_LIMIT`` 个
（96 < 128），更长的数字在到达上限时立即折叠成纯数值状态
（符号 / 尾数大整数 / 小数位数 / 指数），原始字节缓冲随即清空，
所以缓冲峰值与单个数字的总长度无关。短 token 定稿直接走
``int(bytes)`` / ``float(bytes)``，与一次性喂入逐位一致；折叠路径
的浮点转换用整数算术把精确十进制有理数按就近偶数舍入成 IEEE-754
双精度（见 check_extra.py 对拍 float 的 fuzz 验收）。
"""

import struct

# 原始字节缓冲上限：达到即折叠。严格小于 128 字节的峰值预算。
_FOLD_LIMIT = 96

# 数字字符的字节值
_DIGITS = frozenset(range(48, 58))  # '0'..'9'
_MINUS = 45   # '-'
_PLUS = 43    # '+'
_DOT = 46     # '.'
_E_LOWER = 101  # 'e'
_E_UPPER = 69   # 'E'
_QUOTE = 34   # '"'
_BACKSLASH = 92  # '\\'


def _round_even(num, den):
    """round(num / den)，ties-to-even。num、den 均为非负整数，den > 0。"""
    q, r = divmod(num, den)
    if r == 0:
        return q
    twice = r << 1
    if twice > den or (twice == den and (q & 1)):
        q += 1
    return q


def _ge_power2(num, den, e):
    """num / den >= 2**e ？全程整数比较，e 可为负。"""
    if e >= 0:
        return num >= den << e
    return (num << (-e)) >= den


def _rational_to_double(num, den):
    """把正有理数 num/den 转成 IEEE-754 双精度浮点，就近偶数舍入。"""
    # 廉价的量级护栏，避免病态指数触发超大整数运算
    log2_est = num.bit_length() - den.bit_length()
    if log2_est > 1100:
        return struct.unpack(">d", struct.pack(">Q", 0x7FF0000000000000))[0]
    if log2_est < -1100:
        return 0.0

    # E = floor(log2(num/den))
    e = num.bit_length() - 1
    while not _ge_power2(num, den, e):
        e -= 1
    while _ge_power2(num, den, e + 1):
        e += 1

    # 有限双精度的指数上界为 1023；e >= 1024 必为 inf
    # （1024 以上在舍入分支会产生负移位，必须在此截断）
    if e >= 1024:
        return struct.unpack(">d", struct.pack(">Q", 0x7FF0000000000000))[0]

    if e <= -1023:
        # 次正规区间：ULP = 2^-1074，q = round(x / 2^-1074) = round(x * 2^1074)
        q = _round_even(num << 1074, den)
        if q == 0:
            return 0.0
        # q 达到 2^52 时位模式 0x0010000000000000 即最小正规数 2^-1022，
        # 与次正规编码连续，直接采用即可
        bits = q
    else:
        # 正规区间：ULP = 2^(e-52)，q = round(x / ULP) = round(x * 2^k)
        k = 52 - e
        if k >= 0:
            q = _round_even(num << k, den)
        else:
            q = _round_even(num, den << (-k))
        if q >= (1 << 53):
            # 舍入进位到下一个 binade；e 已是最大指数时进位即溢出为 inf
            if e >= 1023:
                return struct.unpack(">d", struct.pack(">Q", 0x7FF0000000000000))[0]
            e += 1
            q = 1 << 52
        bits = ((e + 1023) << 52) | (q - (1 << 52))

    return struct.unpack(">d", struct.pack(">Q", bits))[0]


def _decimal_to_float(sign, mant, frac_digits, exp_value):
    """sign * mant * 10^(exp_value - frac_digits)，mant 为非负整数。"""
    if mant == 0:
        return -0.0 if sign < 0 else 0.0
    d = exp_value - frac_digits
    # log10(mant) 位于 [bitlen(mant)*0.3010..., bitlen(mant)] 之间；
    # 用整数分数 302/1000 与 1 做廉价预判，避免病态指数构造超大整数
    log10_upper = mant.bit_length() + d
    log10_lower = (mant.bit_length() * 302) // 1000 + d
    if log10_lower > 309:
        value = float("inf")
    elif log10_upper < -325:
        value = 0.0
    elif d >= 0:
        value = _rational_to_double(mant * (10 ** d), 1)
    else:
        value = _rational_to_double(mant, 10 ** (-d))
    return -value if sign < 0 else value


class NumberStream:
    """按块喂入一帧数字数组，逐块累计解析结果。

    feed        喂入一块字节（可为空块）
    values      到目前为止已定稿的数值列表（整数保持整数，其余为浮点）
    stats       返回 {"scanned": 累计扫描的字节数, "peak": 未定稿缓冲的峰值字节数}
    reset_stats 清零两项计数（不影响解析状态与已定稿结果）
    """

    def __init__(self):
        # 解析状态："out" 数字之外 / "num" 数字内部 / "str" 字符串内部
        self._mode = "out"
        self._values = []

        # 数字 token 的数值状态（token 一开始就同步维护）
        self._sign = 1
        self._mant = 0
        self._frac = 0
        self._exp = 0
        self._exp_sign = 1
        self._is_float = False
        self._sub = None  # 'sign' | 'mant' | 'frac' | 'es' | 'ed'

        # 原始字节缓冲（短 token 用于走 int()/float() 精确路径）
        self._buf = bytearray()
        self._folded = False

        # 成本计数
        self._scanned = 0
        self._peak = 0

    # ------------------------------------------------------------------ #
    # 外部 API
    # ------------------------------------------------------------------ #
    def feed(self, chunk):
        if isinstance(chunk, str):
            chunk = chunk.encode("utf-8")
        self._scanned += len(chunk)
        for b in chunk:
            if self._mode == "num":
                self._step_num(b)
            elif self._mode == "str":
                self._step_str(b)
            elif self._mode == "stresc":
                # 转义字节（含 \\\" 与 \\\\）原样跳过，回到字符串内部
                self._mode = "str"
            else:
                self._step_out(b)

    def values(self):
        return list(self._values)

    def stats(self):
        return {"scanned": self._scanned, "peak": self._peak}

    def reset_stats(self):
        self._scanned = 0
        self._peak = 0

    def flush(self):
        """帧结束调用：把仍未定稿的数字收尾（正常 JSON 中通常不需要）。"""
        if self._mode == "num":
            self._finalize()
        self._mode = "out"

    # ------------------------------------------------------------------ #
    # 状态机
    # ------------------------------------------------------------------ #
    def _step_out(self, b):
        if b in _DIGITS:
            self._begin_number()
            self._sign = 1
            self._mant = b - 48
            self._sub = "mant"
            self._raw_append(b)
        elif b == _MINUS or b == _PLUS:
            self._begin_number()
            self._sign = -1 if b == _MINUS else 1
            self._sub = "sign"
            self._raw_append(b)
        elif b == _QUOTE:
            self._mode = "str"
        # 其余字节（空白、[ ] , : 等）都是分隔符，留在 out

    def _step_str(self, b):
        if b == _QUOTE:
            self._mode = "out"
        elif b == _BACKSLASH:
            self._mode = "stresc"

    def _step_num(self, b):
        sub = self._sub

        if b in _DIGITS:
            d = b - 48
            if sub == "sign":
                self._mant = d
                self._sub = "mant"
            elif sub == "mant":
                self._mant = self._mant * 10 + d
            elif sub == "frac":
                self._mant = self._mant * 10 + d
                self._frac += 1
            elif sub == "es":
                self._exp = d
                self._sub = "ed"
            else:  # 'ed'
                self._exp = self._exp * 10 + d
            self._raw_append(b)
            return

        if b == _DOT and sub in ("mant",):
            self._is_float = True
            self._sub = "frac"
            self._raw_append(b)
            return

        if (b == _E_LOWER or b == _E_UPPER) and sub in ("mant", "frac"):
            self._is_float = True
            self._exp = 0
            self._exp_sign = 1
            self._sub = "es"
            self._raw_append(b)
            return

        if (b == _PLUS or b == _MINUS) and sub == "es":
            self._exp_sign = -1 if b == _MINUS else 1
            self._sub = "ed"
            self._raw_append(b)
            return

        # 非数字字符：当前 token 定稿，该字节按 out 规则再处理一次
        # （扫描计数在 feed 中只记一次，这里不重复计数）
        self._finalize()
        self._step_out(b)

    # ------------------------------------------------------------------ #
    # token 生命周期
    # ------------------------------------------------------------------ #
    def _begin_number(self):
        self._mode = "num"
        self._sign = 1
        self._mant = 0
        self._frac = 0
        self._exp = 0
        self._exp_sign = 1
        self._is_float = False
        self._sub = None
        self._buf = bytearray()
        self._folded = False

    def _raw_append(self, b):
        if self._folded:
            return
        self._buf.append(b)
        pending = len(self._buf)
        if pending > self._peak:
            self._peak = pending
        if pending >= _FOLD_LIMIT:
            # 数值状态此前已逐字节同步维护，直接丢弃原始字节即可
            self._folded = True
            self._buf.clear()

    def _finalize(self):
        if self._sub in ("sign", "es"):
            raise ValueError("数字缺少有效数位: %r" % bytes(self._buf))

        if not self._folded:
            text = bytes(self._buf)
            if self._is_float:
                value = float(text)
            else:
                value = int(text)
        elif self._is_float:
            value = _decimal_to_float(
                self._sign, self._mant, self._frac, self._exp_sign * self._exp
            )
        else:
            value = self._sign * self._mant

        self._values.append(value)
        self._mode = "out"
        self._buf = bytearray()
        self._folded = False
        self._sub = None
