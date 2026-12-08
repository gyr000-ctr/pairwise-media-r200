
"""小样本方差估计（现象：点少时估低，数据加个大偏移后估计值乱跳）。"""


class Moments:
    """顺序吃数据，随时可问无偏样本方差。

    update      吃进一个数值
    variance    当前的无偏样本方差（少于两个观测时报错）
    count       已吃进的观测数
    stats       返回 {"reads": 已读取的数据元素数}
    reset_stats 清零读取计数
    """

    def __init__(self):
        raise NotImplementedError

    def update(self, value):
        raise NotImplementedError

    def variance(self):
        raise NotImplementedError

    def count(self):
        raise NotImplementedError

    def stats(self):
        raise NotImplementedError

    def reset_stats(self):
        raise NotImplementedError
