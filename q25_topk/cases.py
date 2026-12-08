
"""运行时生成输入（含未公开的隐藏参数）。"""

import random


def blocks(count=60, size=500, seed=11, hi=10 ** 9):
    rnd = random.Random(seed)
    return [[rnd.randrange(hi) for _ in range(size)] for _ in range(count)]


def seen(bs, upto):
    out = []
    for b in bs[:upto]:
        out.extend(b)
    return out


class NaiveTopK:
    """基准：每要一次名次就把已见数据全部排序。"""

    def __init__(self, k):
        self.k = k
        self.kept = []

    def push(self, value):
        self.kept.append(value)

    def push_block(self, values):
        for v in values:
            self.push(v)

    def best(self):
        return sorted(self.kept, reverse=True)[:self.k]
