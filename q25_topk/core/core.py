"""流式 Top-K：单趟扫描 + 有序候选表。

思路
----
始终只保留「已见数据中最大的 k 个值」的多重集，并用一个升序排列的列表
``_top`` 维护（``_top[0]`` 是当前第 k 名的门槛值）：

* 尚未攒满 k 个时直接追加；攒满的那一刻排序一次，之后始终保持升序；
* 新来的值 ``v`` 若不大于门槛 ``_top[0]``，它不可能进入前 k（相等时
  保留已有的并列副本即可——输出只比较值，并列值按个数保留的语义不受
  影响）；否则淘汰最小的 ``_top[0]``，用 ``bisect_right`` 找到插入
  位置并原地维护有序性（移位由 C 层 memmove 完成）。

``best()`` 直接把升序表反转成新的降序列表返回，O(k) 个引用拷贝，
不再对全部已见数据重排。因此总工作量是 O(N) 次 Python 层扫描加上
少量 C 层有序表移位，常驻内存只有 k 个引用（指向输入中已有的 int
对象，不复制数值），与已见总量无关。

每个块只通过一个 ``for v in values`` 按顺序遍历一遍。
"""

from bisect import bisect_right


class TopK:
    """k 为名次个数；push/push_block 喂入，best 返回当前前 k 名（降序）。

    块是一次性可迭代对象：只能按顺序取一遍，元素取走即记一次读取。
    best 的返回值与把已见数据整体精确排序后取前 k 名逐元素相同
    （并列值按个数保留）。
    """

    __slots__ = ("k", "_top")

    def __init__(self, k):
        if not isinstance(k, int) or isinstance(k, bool) or k < 0:
            raise ValueError("k 必须是非负整数")
        self.k = k
        # 升序的前 k 名多重集；未攒满时是已见的全部元素（追加序，
        # 攒满 k 的瞬间排序并在之后一直保持有序）。
        self._top = []

    def push(self, value):
        """喂入单个值。"""
        k = self.k
        if k == 0:
            return
        top = self._top
        if len(top) < k:
            top.append(value)
            if len(top) == k:
                top.sort()
            return
        # 已满：top 为升序，top[0] 是第 k 名门槛。
        if value > top[0]:
            i = bisect_right(top, value)
            top.pop(0)
            top.insert(i - 1, value)

    def push_block(self, values):
        """按顺序遍历一个块恰好一遍，逐值并入前 k 候选。"""
        k = self.k
        if k == 0:
            # k=0 不需要保留任何东西，但仍把块按顺序消费完，
            # 以符合「块送到即取一遍」的流式契约。
            for _ in values:
                pass
            return

        top = self._top
        br = bisect_right
        for value in values:
            if len(top) < k:
                top.append(value)
                if len(top) == k:
                    # 攒满的瞬间建立有序不变量（整个生命周期只排序这一次）。
                    top.sort()
            elif value > top[0]:
                # 淘汰最小门槛 top[0]，把 value 插到有序表的正确位置。
                i = br(top, value)
                top.pop(0)
                top.insert(i - 1, value)

    def best(self):
        """返回当前前 k 名，降序；每次返回全新列表，调用方修改不影响内部状态。"""
        k = self.k
        top = self._top
        if k == 0 or not top:
            return []
        if len(top) < k:
            # 元素还不足 k：top 是追加序的全部已见值，整体降序返回。
            return sorted(top, reverse=True)
        # 已满且 top 升序：反转拷贝即精确的降序前 k 名。
        return top[::-1]
