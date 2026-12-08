
"""运行时生成输入（含未公开的隐藏参数）。"""

import random


class Meter:
    """读取计数代理：每取走一个元素就记一次。"""

    def __init__(self):
        self.reads = 0

    def reset(self):
        self.reads = 0


class Tracked:
    """一次性块：只能按顺序取一遍，取走一个元素记一次读取。"""

    __slots__ = ("_vals", "_meter", "_i")

    def __init__(self, values, meter):
        self._vals = list(values)
        self._meter = meter
        self._i = 0

    def __iter__(self):
        if self._i:
            raise RuntimeError("块只能按顺序取一遍")
        return self

    def __next__(self):
        if self._i >= len(self._vals):
            raise StopIteration
        v = self._vals[self._i]
        self._i += 1
        self._meter.reads += 1
        return v

    def __len__(self):
        return len(self._vals)


def blocks(count=240, size=125, seed=11, hi=10 ** 9):
    rnd = random.Random(seed)
    return [[rnd.randrange(hi) for _ in range(size)] for _ in range(count)]


def ties(count=40, size=250, seed=5, hi=40):
    """取值跨度很小：并列值极多，且含负数与 0。"""
    rnd = random.Random(seed)
    half = hi // 2
    return [[rnd.randrange(hi) - half for _ in range(size)] for _ in range(count)]


def tracked(bs, meter):
    return [Tracked(b, meter) for b in bs]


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
