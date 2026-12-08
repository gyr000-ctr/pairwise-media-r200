
"""公开检查：只验性质与预算。"""
import json
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def parse(data, pattern, seed=3):
    st = core.NumberStream()
    for piece in cases.chunks(data, pattern, seed):
        st.feed(piece)
    return st, st.values()


def main():
    # 性质 1：任意切分与整体喂入等价
    for kind, n, seed in (("plain", 600, 5), ("floaty", 300, 17), ("mixed", 400, 91)):
        data = cases.payload(kind, n, seed)
        want = json.loads(data.decode("ascii"))
        for pattern, cseed in (("whole", 0), ("bytes", 0), ("small", 11), ("large", 23)):
            st, got = parse(data, pattern, cseed)
            if got != want:
                for i, (a, b) in enumerate(zip(got, want)):
                    if a != b:
                        fail("kind=%s pattern=%s 第 %d 项 %r != %r" % (kind, pattern, i, a, b))
                fail("kind=%s pattern=%s 元素个数 %d != %d" % (kind, pattern, len(got), len(want)))
            # 性质 2：两项成本预算
            st2 = core.NumberStream()
            st2.reset_stats()
            for piece in cases.chunks(data, pattern, cseed):
                st2.feed(piece)
            st = st2.stats()
            if st["scanned"] > len(data) * 1.2:
                fail("kind=%s pattern=%s 扫描 %d 字节超过总长 %d 的 1.2 倍"
                     % (kind, pattern, st["scanned"], len(data)))
            if st["peak"] > 128:
                fail("kind=%s pattern=%s 峰值缓冲 %d 字节超过 128" % (kind, pattern, st["peak"]))

    # 性质 3：空块不影响结果与计数
    data = cases.payload("plain", 40, 3)
    st = core.NumberStream()
    for piece in cases.chunks(data, "small", 5):
        st.feed(b"")
        st.feed(piece)
        st.feed(b"")
    if st.values() != json.loads(data.decode("ascii")):
        fail("空块改变了结果")
    if st.stats()["scanned"] > len(data) * 1.2:
        fail("空块把扫描计数放大了")

    # 性质 4：句内边界（符号/小数点/指数被切开）
    tricky = b'[-0.5e-3,1E+2,-7, 0 ,1e300 ,-1.25 ]'
    want = json.loads(tricky.decode("ascii"))
    for pattern in ("bytes", "small", "whole"):
        st, got = parse(tricky, pattern, 7)
        if got != want:
            fail("边界帧 pattern=%s 结果 %r != %r" % (pattern, got, want))

    # 性质 5：两个实例互不影响
    a = core.NumberStream()
    b = core.NumberStream()
    a.feed(b"[1,2,")
    b.feed(b"[9,9]")
    a.feed(b"3]")
    if a.values() != [1, 2, 3] or b.values() != [9, 9]:
        fail("两个实例共享了状态")
    if a.stats()["scanned"] != 7 or a.stats()["peak"] > 8:
        fail("单实例计数不对")

    print("OK streamjson values=%d" % len(want))
    sys.exit(0)


if __name__ == "__main__":
    main()
