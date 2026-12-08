
"""流式 Top-K（现象：答案对，但每块都全排序，且常驻内存随已见数据一起涨）。"""


class TopK:
    """k 为名次个数；push/push_block 喂入，best 返回当前前 k 名（降序，含重复）。"""

    def __init__(self, k):
        raise NotImplementedError

    def push(self, value):
        raise NotImplementedError

    def push_block(self, values):
        raise NotImplementedError

    def best(self):
        raise NotImplementedError
