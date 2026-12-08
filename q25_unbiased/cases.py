
"""运行时生成输入（含未公开的隐藏参数）。"""


class Stream:
    """一次性数据源：只能顺序读，读了几个元素记在它自己身上。"""

    def __init__(self, values):
        self._vals = list(values)
        self._i = 0
        self.reads = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._i >= len(self._vals):
            raise StopIteration
        v = self._vals[self._i]
        self._i += 1
        self.reads += 1
        return v


def sample(case="ramp", seed=7):
    if case == "four":
        return Stream([1, 2, 3, 4])
    if case == "ramp":
        base, step, n = 10 ** 9, 2.0 ** -20, 512
    elif case == "deep":
        base, step, n = 2.0 ** 40, 2.0 ** -10, 300
    elif case == "wide":
        base, step, n = 0.0, 0.5, 2000
    else:
        raise ValueError(case)
    if seed != 7:
        base += (seed % 7) * 2.0 ** -18
    return Stream([base + i * step for i in range(n)])


def shape(case="ramp"):
    """该构造的真值信息：元素个数与等距步长。"""
    if case == "four":
        return 4, 1.0
    if case == "ramp":
        return 512, 2.0 ** -20
    if case == "deep":
        return 300, 2.0 ** -10
    if case == "wide":
        return 2000, 0.5
    raise ValueError(case)
