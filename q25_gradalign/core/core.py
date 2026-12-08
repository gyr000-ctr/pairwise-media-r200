
"""批处理窗口内的梯度累积（现象：切分方式一变，窗口梯度就跟着变）。"""

_STATS = {"reads": 0, "peak": 0}


def reset_stats():
    _STATS["reads"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def window_grad(parts):
    """parts: [(样本数, 该段的平均梯度列表), ...]。返回整个窗口的平均梯度。"""
    raise NotImplementedError
