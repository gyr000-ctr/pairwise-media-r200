
"""运行时生成输入（含未公开的隐藏参数）。"""

import random

_TOKENS = {
    "even": [12, 12, 12, 12, 12, 12],
    "mixed": [40, 3, 17, 1, 25, 8],
    "skewed": [1, 2, 500, 7, 13, 64],
    "ragged": [3, 111, 1, 47, 19, 2, 88],
}


def window(case="mixed", seed=7, width=48):
    rnd = random.Random(seed)
    if case not in _TOKENS:
        raise ValueError(case)
    return [(n, [rnd.uniform(-2.0, 2.0) for _ in range(width)]) for n in _TOKENS[case]]


def refine(parts):
    """把每段拆成两段：样本数对半，标注的均值不变。"""
    out = []
    for n, g in parts:
        a = n // 2
        out.append((a, g))
        out.append((n - a, g))
    return out


def repeat(parts, at=0, times=9):
    """把某一段真的重复若干次（样本数不变）。"""
    out = list(parts)
    n, g = out[at]
    out[at:at + 1] = [(n, g)] * times
    return out


def restamp(parts, at=0, times=9):
    """只把某一段标注的样本数放大若干倍。"""
    out = list(parts)
    n, g = out[at]
    out[at] = (n * times, g)
    return out


def naive_grad(parts):
    """线上现有实现：每段先按自己的样本数归一，再按段数取平均。"""
    if not parts:
        return []
    width = len(parts[0][1])
    acc = [0.0] * width
    for n, g in parts:
        if n <= 0:
            continue
        for i in range(width):
            acc[i] += g[i] / n
    k = len(parts)
    return [v / k for v in acc]
