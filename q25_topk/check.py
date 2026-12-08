
"""公开检查：只验性质与三条预算，阈值都按参考实现实测值留 30% 余量。"""
import sys
import time
import tracemalloc

import cases
import core

KS = (1, 100, 1000)
SPEEDUP = 22.0                            # 参考实现最紧的一档实测 28.8 倍，留 30% 余量
CAPS = {1: 640, 100: 2560, 1000: 27648}   # 参考实现峰值 360/1928/20984 字节，留 30% 余量
                                          # （k=1 档的峰值被对象头开销主导，余量略大）
READ_SLACK = 1.3


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def fastest(fn, reps=3):
    best = None
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        if best is None or dt < best:
            best = dt
    return best


def drive(cls, k, bs):
    t = cls(k)
    for b in bs:
        t.push_block(b)
        t.best()
    return t


def main():
    # 性质 1：并列值极多时逐块都与全量精确排序的前 k 名逐元素相同
    small = cases.ties(40, 250, 5, 40)
    for k in (1, 3, 17, 100, 1000):
        ref = cases.NaiveTopK(k)
        t = core.TopK(k)
        for i, b in enumerate(small):
            ref.push_block(b)
            t.push_block(list(b))
            got = t.best()
            want = ref.best()
            if got != want:
                fail("第 %d 块后 k=%d 的名次与全量精确排序不一致：%r != %r"
                     % (i + 1, k, got[:8], want[:8]))

    # 性质 2：大跨度取值下逐块一致（隐藏规模）
    wide = cases.blocks(12, 300, 7, 10 ** 9)
    ref = cases.NaiveTopK(64)
    t = core.TopK(64)
    for i, b in enumerate(wide):
        ref.push_block(b)
        t.push_block(list(b))
        if t.best() != ref.best():
            fail("第 %d 块后 k=64 的名次与全量精确排序不一致" % (i + 1))

    # 性质 3：边界与退化输入
    if core.TopK(0).best() != []:
        fail("k=0 应返回空")
    if core.TopK(5).best() != []:
        fail("没喂数据应返回空")
    few = core.TopK(9)
    few.push_block([3, 1, 2])
    if few.best() != [3, 2, 1]:
        fail("元素少于 k 时应全降序返回")
    tie = core.TopK(3)
    tie.push_block([5, 5, 5, 5])
    if tie.best() != [5, 5, 5]:
        fail("并列值应按个数保留")
    single = core.TopK(1)
    for v in (7, 2, 9, 4, 9):
        single.push(v)
    if single.best() != [9]:
        fail("k=1 时应为最大值")
    mid = core.TopK(4)
    mid.push_block([1, 8, 3])
    mid.best()
    mid.push_block([9, 2])
    if mid.best() != [9, 8, 3, 2]:
        fail("中途取名次改变了状态")
    try:
        core.TopK(-1)
        fail("负名次数应报错")
    except ValueError:
        pass

    # 三条预算：k=1、k=100、k=1000 三档必须同时达标
    bs = cases.blocks(240, 125, 11, 10 ** 9)
    total = sum(len(b) for b in bs)
    report = []
    for k in KS:
        # 预算 1：每块单趟，元素只按顺序取一遍
        meter = cases.Meter()
        t = core.TopK(k)
        for b in cases.tracked(bs, meter):
            t.push_block(b)
        if meter.reads > total * READ_SLACK:
            fail("k=%d 读了 %d 个元素，超过元素总数 %d 的 %.1f 倍"
                 % (k, meter.reads, total, READ_SLACK))

        # 预算 2：常驻内存峰值
        tracemalloc.start()
        tracemalloc.reset_peak()
        base0 = tracemalloc.get_traced_memory()[0]
        t = core.TopK(k)
        for b in bs:
            t.push_block(b)
            t.best()
        peak = tracemalloc.get_traced_memory()[1] - base0
        tracemalloc.stop()
        if peak > CAPS[k]:
            fail("k=%d 常驻内存峰值 %d 字节，超过 %d 字节"
                 % (k, peak, CAPS[k]))

        # 预算 3：加速
        t_base = fastest(lambda: drive(cases.NaiveTopK, k, bs))
        t_mine = fastest(lambda: drive(core.TopK, k, bs))
        if t_mine * SPEEDUP > t_base:
            fail("k=%d 加速只有 %.1f 倍（基准 %.2f ms，本实现 %.2f ms）"
                 % (k, t_base / t_mine, t_base * 1e3, t_mine * 1e3))
        report.append((k, t_base * 1e3, t_mine * 1e3, t_base / t_mine, peak, meter.reads))

    print("OK topk " + "  ".join(
        "k=%d base=%.0fms mine=%.2fms speedup=%.0fx peak=%dB reads=%d" % r for r in report))
    sys.exit(0)


if __name__ == "__main__":
    main()
