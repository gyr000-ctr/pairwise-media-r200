
"""批处理窗口内的梯度累积（现象：切分方式一变，窗口梯度就跟着变）。

窗口的梯度只由窗口里所有 token 决定：

    G = sum_i n_i * g_i / sum_i n_i

g_i 是第 i 段自己的平均梯度，n_i 是该段的 token 数。按 token 数加权后，
把任意一段拆成若干段（只要子段均值和样本数和能还原这一段，标注的均值不变）
结果都不变；按段数平均或按 1/n 加权（线上现有实现）则会随切分漂移，
且段与段的样本数差得越大偏得越狠。

实现要点
--------
* 每个坐标独立累加：最外层循环是坐标，每段的第 i 个元素只被读一次
  （除返回值外只有常数个累加器，读取次数恰好等于非零段的元素数）。
* 累加在精确整数域完成：float 都是二进制有理数，x.as_integer_ratio()
  给出 (分子, 2 的幂分母)，n*g 就是整数乘整数。所有项对齐到同一个
  2 的幂标度后相加，没有任何舍入。
* 只在最后做一次整数除法，CPython 的 int/int 真除法是正确舍入的。
  因此任何切分下得到的是同一个正确舍入的 float——逐位相同，drift 恰为 0，
  而不只是压在 1e-12 以内。
* 非有限值（inf/nan）不走整数路径，按 IEEE 语义传播，样本数为 0 的段整体忽略。
"""

_STATS = {"reads": 0, "peak": 0}


def reset_stats():
    _STATS["reads"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def _count(n):
    """把样本数规整成非负整数；非法值抛 ValueError。"""
    if isinstance(n, bool):
        return int(n)
    if isinstance(n, float):
        if not n.is_integer():
            raise ValueError("样本数必须是整数: %r" % (n,))
        n = int(n)
    if not isinstance(n, int):
        raise ValueError("样本数必须是整数: %r" % (n,))
    if n < 0:
        raise ValueError("样本数不能为负: %r" % (n,))
    return n


def window_grad(parts):
    """parts: [(样本数, 该段的平均梯度列表), ...]。返回整个窗口的平均梯度。

    返回 sum_i n_i * g_i / sum_i n_i，与段的切分方式无关。
    样本数为 0 的段被忽略（其梯度一个元素也不读）；全为 0 时返回同宽度的零梯度。
    """
    parts = list(parts)
    if not parts:
        return []

    width = len(parts[0][1])
    counts = []
    for n, g in parts:
        if len(g) != width:
            raise ValueError("窗口内梯度长度不一致: %d vs %d" % (width, len(g)))
        counts.append(_count(n))

    total = sum(counts)
    # 唯一的宽度级结构就是返回值本身：一个梯度宽度，原地填好。
    _STATS["peak"] = max(_STATS["peak"], width)
    if total == 0:
        return [0.0] * width

    out = [0.0] * width
    for i in range(width):
        # 精确整数累加：num 是数值，k 是它隐含的 2^-k 分母标度。
        num = 0
        k = 0
        has_nan = has_pos_inf = has_neg_inf = False
        for n, (_, g) in zip(counts, parts):
            if n == 0:
                continue
            _STATS["reads"] += 1
            x = g[i]
            try:
                # 精确展开成 m / 2^k（k >= 0）；int 得到 (x, 1)。
                m, den = x.as_integer_ratio()
            except (AttributeError, TypeError, ValueError, OverflowError):
                # inf / nan 或非常规数值：按浮点语义传播。
                f = float(x)
                if f != f:
                    has_nan = True
                elif f == float("inf"):
                    has_pos_inf = True
                elif f == float("-inf"):
                    has_neg_inf = True
                else:  # 有 as_integer_ratio 之外的数值类型，退回 float 精确值
                    i2, d2 = f.as_integer_ratio()
                    tk = d2.bit_length() - 1
                    p = n * i2
                    if tk > k:
                        num <<= tk - k
                        k = tk
                    else:
                        p <<= k - tk
                    num += p
                continue
            tk = den.bit_length() - 1
            p = n * m
            if tk > k:
                num <<= tk - k
                k = tk
            else:
                p <<= k - tk
            num += p

        if has_nan or (has_pos_inf and has_neg_inf):
            out[i] = float("nan")
        elif has_pos_inf:
            out[i] = float("inf")
        elif has_neg_inf:
            out[i] = float("-inf")
        else:
            # 正确舍入的一次除法；这是全程唯一的舍入点。
            try:
                out[i] = num / (total << k)
            except OverflowError:
                out[i] = float("inf") if num > 0 else float("-inf")
    return out
