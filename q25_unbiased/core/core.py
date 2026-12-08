"""小样本无偏方差估计：单趟顺序读，抗大偏移，相对误差远小于 1e-12。

现象根因：
- 朴素实现把 ``(sum(x^2) - sum(x)^2/n)/(n-1)`` 直接用 float 算。数据整体带大偏移
  （如 1e9、2^40）时，两个量都很大而差值很小，发生灾难性抵消，结果乱跳甚至为负；
  而且它天然需要两趟遍历。

做法：
- ``update`` 把每个浮点值按精确有理数（``float`` 的二进制值）累加一阶和、二阶和。
  浮点值转 ``Fraction`` 是精确的，累加过程没有任何舍入，因此不存在抵消问题。
- ``variance`` 用精确有理数算出无偏样本方差，最后一次做正确舍入到 ``float``
  （整数真除法，误差 <= 0.5 ulp，相对误差约 1e-16）。
- 每元素只被消费一次，内存 O(1)，不做回读；有界误差与数据偏移量无关。
"""

from fractions import Fraction


class Moments:
    """顺序吃数据，随时可问无偏样本方差。

    update      吃进一个数值
    variance    当前的无偏样本方差（少于两个观测时报错）
    count       已吃进的观测数
    stats       返回 {"reads": 已读取的数据元素数}
    reset_stats 清零读取计数
    """

    __slots__ = ("_n", "_sum", "_sumsq", "_reads")

    def __init__(self):
        self._n = 0
        self._sum = Fraction(0)
        self._sumsq = Fraction(0)
        self._reads = 0

    def update(self, value):
        """吃进一个数据元素（只消费一次，不做回读）。"""
        x = Fraction(value)  # 浮点值 -> 精确有理数，无信息丢失
        self._n += 1
        self._sum += x
        self._sumsq += x * x
        self._reads += 1

    def variance(self):
        """无偏样本方差；少于两个观测时抛 ValueError。

        精确公式：``(sum(x^2) - sum(x)^2/n) / (n-1)``，全程有理数运算，
        只在最后返回时舍入一次。
        """
        n = self._n
        if n < 2:
            raise ValueError("variance requires at least two observations, got %d" % n)
        mean_of_squares = self._sumsq / n
        correction = self._sum * self._sum / (n * n)  # = (sum/n)^2
        # 精确的无偏方差，最后一步才落到 float（正确舍入）
        return float((mean_of_squares - correction) * Fraction(n, n - 1))

    def count(self):
        """已吃进的观测数。"""
        return self._n

    def stats(self):
        """读取统计：每个元素进 update 记一次读取。"""
        return {"reads": self._reads}

    def reset_stats(self):
        """清零读取计数（累计的数据保持不变）。"""
        self._reads = 0
