
"""运行时生成输入（含未公开的隐藏参数）。"""

import random


def payload(kind="plain", n=600, seed=5):
    rnd = random.Random(seed)
    body = []
    for i in range(n):
        if kind == "plain":
            body.append(str(rnd.randint(-9999, 9999)))
        elif kind == "floaty":
            body.append("%.6g" % rnd.uniform(-1e6, 1e6))
        elif kind == "mixed":
            if i % 3 == 0:
                body.append("%.9g" % (rnd.uniform(-1.0, 1.0) * 10.0 ** rnd.randint(-8, 8)))
            elif i % 3 == 1:
                body.append(str(rnd.randint(-10 ** 6, 10 ** 6)))
            else:
                body.append("%.5e" % rnd.uniform(-1e3, 1e3))
        else:
            raise ValueError(kind)
    return ("[ " + " ,\n".join(body) + " ]\n").encode("ascii")


def chunks(data, pattern="small", seed=3):
    n = len(data)
    if pattern == "whole":
        return [bytes(data)]
    if pattern == "bytes":
        return [bytes(data[i:i + 1]) for i in range(n)]
    rnd = random.Random(seed)
    lo, hi = (1, 7) if pattern == "small" else (5, 23)
    out = []
    i = 0
    while i < n:
        k = rnd.randint(lo, hi)
        out.append(bytes(data[i:i + k]))
        i += k
    return out
