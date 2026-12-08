
"""流式数字数组读取（现象：切块位置一变，结果就对不上，成本也说不清）。"""


class NumberStream:
    """按块喂入一帧数字数组，逐块累计解析结果。

    feed        喂入一块字节（可为空块）
    values      到目前为止已定稿的数值列表（整数保持整数，其余为浮点）
    stats       返回 {"scanned": 累计扫描的字节数, "peak": 未定稿缓冲的峰值字节数}
    reset_stats 清零两项计数
    """

    def __init__(self):
        raise NotImplementedError

    def feed(self, chunk):
        raise NotImplementedError

    def values(self):
        raise NotImplementedError

    def stats(self):
        raise NotImplementedError

    def reset_stats(self):
        raise NotImplementedError
