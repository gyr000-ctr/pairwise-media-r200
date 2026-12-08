
"""运行时生成输入（含未公开的隐藏参数）。"""

import random


def segments(n=1200, seed=101, span=100000, width_frac=0.5):
    rnd = random.Random(seed)
    lows = [rnd.randrange(0, span) for _ in range(n)]
    highs = [a + rnd.randrange(1, max(2, int(span * width_frac))) for a in lows]
    return lows, highs


def points(q=150, seed=202, span=100000):
    rnd = random.Random(seed)
    return [rnd.randrange(0, span) for _ in range(q)]


def baseline_counts(lows, highs, points):
    """基准实现：逐个比较（先把两列配成对，再对每个查询点扫一遍）。"""
    pairs = list(zip(lows, highs))
    out = []
    for p in points:
        hit = [i for i, (a, b) in enumerate(pairs) if a <= p < b]
        out.append(len(hit))
    return out
