
"""流式 Top-K（现象：结果对不上并列值，每块都全排序，常驻内存随已见数据一起涨）。"""


class TopK:
    """k 为名次个数；push/push_block 喂入，best 返回当前前 k 名（降序排列）。

    块是一次性可迭代对象：只能按顺序取一遍，元素取走即记一次读取。
    best 的返回值必须与把已见数据整体精确排序后取前 k 名逐元素相同（并列值按个数保留）。
    """

    def __init__(self, k):
        raise NotImplementedError

    def push(self, value):
        raise NotImplementedError

    def push_block(self, values):
        raise NotImplementedError

    def best(self):
        raise NotImplementedError
