"""补充验收（公开 check.py 之外的性质核对）。

覆盖：
1. 每个单切点、双切点穷举 + 随机多切点：与一次性喂入逐值一致；
2. 折叠路径（>96 字节的长数字）：浮点与 float() 逐位一致，
   大整数与 int() 完全相等，且峰值缓冲 <= 128；
3. 边界值：-0.0、次正规、溢出 inf、下溢 0、tie-to-even、
   畸形指数与符号被切开；
4. 字符串内的数字形态被跳过、转义引号；
5. flush/reset_stats 语义。

运行：cd q25_streamjson && python check_extra.py
"""

import random
import struct
import sys

import core


def bits(x):
    return struct.pack(">d", x).hex()


def feed_all(stream, pieces):
    for p in pieces:
        stream.feed(p)
    return stream


def whole_values(data):
    st = core.NumberStream()
    st.feed(data)
    return st.values()


def check(cond, msg):
    if not cond:
        print("FAIL", msg)
        sys.exit(1)


def splits_all(data):
    """所有单切点与双切点。"""
    n = len(data)
    for k in range(n + 1):
        yield [data[:k], data[k:]]
    for i in range(n + 1):
        for j in range(i, n + 1):
            yield [data[:i], data[i:j], data[j:]]


def random_splits(data, rnd, count):
    n = len(data)
    for _ in range(count):
        cuts = sorted(rnd.sample(range(1, n), k=min(rnd.randint(1, 6), n - 1))) if n > 1 else []
        pieces, prev = [], 0
        for c in cuts:
            pieces.append(data[prev:c])
            prev = c
        pieces.append(data[prev:])
        yield pieces


# --------------------------------------------------------------------- #
# 1. 切点穷举
# --------------------------------------------------------------------- #
FRAMES = [
    b"[0,1,-1]",
    b"[-0.5e-3,1E+2,-7, 0 ,1e300 ,-1.25 ]",
    b'["a,b[ -3", 1, "-3.5", 2.5 , 7]',
    b'["esc\\" quote, -9", 4, 5e-2]',
    b"[3.141592653589793,2.718281828459045,-0.0,1e10,1E-10]",
    b"[ 100 , -200 ,\n 300 \t, 400 ]",
]

for data in FRAMES:
    want = whole_values(data)
    for pieces in splits_all(data):
        st = core.NumberStream()
        feed_all(st, pieces)
        check(st.values() == want, "穷举切点 %r -> %r != %r" % (pieces, st.values(), want))
    rnd = random.Random(2026)
    for pieces in random_splits(data, rnd, 200):
        st = core.NumberStream()
        feed_all(st, pieces)
        check(st.values() == want, "随机切点 %r -> %r != %r" % (pieces, st.values(), want))
print("[1] 单/双切点穷举 + 随机多切点：一致")

# 随机长帧：字节级切块也要等价
rnd = random.Random(77)
for trial in range(40):
    n = rnd.randint(1, 80)
    toks = []
    for _ in range(n):
        kind = rnd.randint(0, 4)
        if kind == 0:
            toks.append(str(rnd.randint(-10 ** 12, 10 ** 12)))
        elif kind == 1:
            toks.append("%.12g" % rnd.uniform(-1e9, 1e9))
        elif kind == 2:
            toks.append("%.5e" % rnd.uniform(-1e3, 1e3))
        elif kind == 3:
            toks.append("0." + "0" * rnd.randint(0, 20) + str(rnd.randint(1, 9999)))
        else:
            toks.append(str(rnd.randint(0, 10 ** 9)))
    data = ("[" + ",".join(toks) + "]").encode("ascii")
    want = whole_values(data)
    for pieces in random_splits(data, rnd, 30):
        st = core.NumberStream()
        feed_all(st, pieces)
        check(st.values() == want, "随机长帧切块 trial=%d" % trial)
print("[2] 40 组随机长帧 x 30 组切分：一致")

# --------------------------------------------------------------------- #
# 2. 折叠路径：>96 字节的长数字
# --------------------------------------------------------------------- #
long_tokens = [
    # 超长整数（200 位）
    ("1" * 200, False),
    ("-" + "9" * 200, False),
    ("0" * 50 + "123456789" * 20, False),
    # 超长小数尾数
    ("0." + "0" * 150 + "1", True),
    ("3." + "1415926535" * 30, True),
    ("-" + "1" * 100 + "." + "2" * 100, True),
    # 长尾数 + 指数（折叠发生在指数之前，指数状态继续数值维护）
    ("1." + "0" * 120 + "e+10", True),
    ("9." + "9" * 150 + "e-300", True),
    ("-" + "5" * 120 + "e-40", True),
    ("0." + "1" * 300 + "e300", True),
    # 巨大/极小指数
    ("1e99999", True),
    ("1e-99999", True),
    ("-" + "1" * 100 + "e+9999", True),
    ("0." + "0" * 400 + "1e100", True),
]

for text, is_float in long_tokens:
    data = ("[" + text + "]").encode("ascii")
    # 整喂与逐字节喂两种方式都要对
    st_whole = core.NumberStream()
    st_whole.feed(data)
    st_byte = core.NumberStream()
    for i in range(len(data)):
        st_byte.feed(data[i:i + 1])
    got_w = st_whole.values()
    got_b = st_byte.values()
    check(len(got_w) == 1 and got_w == got_b, "长数字两种喂法不一致: %s" % text[:30])
    got = got_w[0]
    if is_float:
        ref = float(text)
        check(bits(got) == bits(ref),
              "长浮点 %s... 位模式 %s != %s" % (text[:20], bits(got), bits(ref)))
    else:
        check(got == int(text), "长整数不一致: %s..." % text[:20])
    check(st_byte.stats()["peak"] <= 128,
          "长数字峰值 %d 超 128" % st_byte.stats()["peak"])
    check(st_byte.stats()["scanned"] == len(data), "长数字扫描计数虚高")
print("[3] 折叠路径：float/int 对拍一致，峰值 <= 128")

# 随机长浮点 fuzz：与 float() 逐位对拍（含次正规与 tie）
rnd = random.Random(31337)
for trial in range(500):
    sign = "-" if rnd.random() < 0.5 else ""
    int_len = rnd.randint(1, 3)
    int_part = "".join(str(rnd.randint(0, 9)) for _ in range(int_len))
    frac_len = rnd.randint(90, 260)  # 保证总长 > 96 触发折叠
    frac_part = "".join(str(rnd.randint(0, 9)) for _ in range(frac_len))
    exp = rnd.randint(-350, 350)
    text = "%s%s.%se%+d" % (sign, int_part, frac_part, exp)
    data = ("[" + text + "]").encode("ascii")
    st = core.NumberStream()
    st.feed(data)
    got = st.values()[0]
    ref = float(text)
    check(bits(got) == bits(ref),
          "fuzz 浮点不一致\n  text=%s\n  got=%s ref=%s" % (text[:60], bits(got), bits(ref)))
print("[4] 500 组随机超长浮点：与 float() 位级一致（含次正规/溢出/tie）")

# 已知边界值
edge = [
    ("-0.0", bits(-0.0)),
    ("0.0", bits(0.0)),
    ("5e-324", bits(5e-324)),        # 最小次正规
    ("2.47e-324", bits(0.0)),         # 下溢到 0
    ("1.7976931348623157e308", bits(1.7976931348623157e308)),  # 最大正规
    ("1.8e308", bits(float("inf"))),  # 溢出
    ("9007199254740993", bits(9007199254740992.0)),  # tie-to-even
    ("-9007199254740993", bits(-9007199254740992.0)),
    ("1e23", bits(1e23)),
    ("123456789012345678901234567890", bits(float("123456789012345678901234567890"))),
]
for text, want_bits in edge:
    data = ("[" + text + "]").encode("ascii")
    st = core.NumberStream()
    st.feed(data)
    got = st.values()[0]
    check(bits(got) == want_bits, "边界值 %s -> %s != %s" % (text, bits(got), want_bits))
    # 逐字节喂同样一致
    st2 = core.NumberStream()
    for i in range(len(data)):
        st2.feed(data[i:i + 1])
    check(bits(st2.values()[0]) == want_bits, "边界值 %s 逐字节喂不一致" % text)
print("[5] 边界值（-0.0/次正规/inf/tie-to-even）：一致")

# --------------------------------------------------------------------- #
# 3. 帧内多枚长数字：峰值不累积
# --------------------------------------------------------------------- #
data = b"[" + b",".join([b"1." + b"7" * 150] * 20) + b"]"
st = core.NumberStream()
for i in range(0, len(data), 3):
    st.feed(data[i:i + 3])
check(st.stats()["peak"] <= 128, "多枚长数字峰值 %d" % st.stats()["peak"])
check(len(st.values()) == 20, "长数字个数")
check(all(bits(v) == bits(float("1." + "7" * 150)) for v in st.values()), "长数字序列值错误")
print("[6] 20 枚连续长数字：峰值 %d 仍 <= 128" % st.stats()["peak"])

# --------------------------------------------------------------------- #
# 4. 空块、实例隔离、reset_stats、flush
# --------------------------------------------------------------------- #
data = b"[1,2,3]"
st = core.NumberStream()
for i in range(len(data) + 1):
    st.feed(b"")
    if i < len(data):
        st.feed(data[i:i + 1])
    st.feed(b"")
check(st.values() == [1, 2, 3], "空块影响结果")
check(st.stats()["scanned"] == 7, "空块放大扫描计数: %d" % st.stats()["scanned"])

a, b = core.NumberStream(), core.NumberStream()
a.feed(b"[1,2,"); b.feed(b"[9,9]"); a.feed(b"3]")
check(a.values() == [1, 2, 3] and b.values() == [9, 9], "实例状态串扰")

st = core.NumberStream()
st.feed(b"[1,2")
st.reset_stats()
st.feed(b",3]")
check(st.values() == [1, 2, 3], "reset_stats 破坏解析状态")
check(st.stats()["scanned"] == 3, "reset_stats 未清零: %d" % st.stats()["scanned"])

st = core.NumberStream()
st.feed(b"[1,2.5")
check(st.values() == [1], "未收尾 token 不应提前定稿")
st.flush()
check(st.values() == [1, 2.5], "flush 未收尾失败")
st.feed(b",9]")
check(st.values() == [1, 2.5, 9], "flush 后无法继续")
print("[7] 空块/实例隔离/reset_stats/flush：语义正确")

# --------------------------------------------------------------------- #
# 5. 预算总核对：扫描 <= 1.2x，峰值 <= 128，跨多种切分
# --------------------------------------------------------------------- #
import cases
for kind, n, seed in (("plain", 600, 5), ("floaty", 300, 17), ("mixed", 400, 91)):
    payload = cases.payload(kind, n, seed)
    for pattern, cseed in (("whole", 0), ("bytes", 0), ("small", 11), ("large", 23)):
        st = core.NumberStream()
        for piece in cases.chunks(payload, pattern, cseed):
            st.feed(piece)
        s = st.stats()
        check(s["scanned"] <= len(payload) * 1.2, "预算 scanned 超标")
        check(s["peak"] <= 128, "预算 peak 超标")
print("[8] 公开载荷全部切分模式：scanned=%.2fx、peak<=128" %
      (st.stats()["scanned"] / len(payload)))

print("OK check_extra 全部通过")
