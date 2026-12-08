
"""公开检查：只验性质与两条预算。"""
import sys
import time
import tracemalloc

import cases
import core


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


def drive(cls, k, bs, stop_at=None):
    t = cls(k)
    for i, b in enumerate(bs):
        t.push_block(b)
        t.best()
        if stop_at is not None and i + 1 == stop_at:
            return t
    return t


def main():
    # 性质 1：逐块都与整体排序一致（含重复与负数）
    bs = cases.blocks(12, 40, 5, 1000)
    ref = cases.NaiveTopK(7)
    mine = core.TopK(7)
    for b in bs:
        ref.push_block(b)
        mine.push_block(b)
        if mine.best() != ref.best():
            fail("逐块名次不一致")
    neg = [[-i, -i, i] for i in range(30)]
    t = core.TopK(5)
    for b in neg:
        t.push_block(b)
    nv = cases.NaiveTopK(5)
    for b in neg:
        nv.push_block(b)
    if t.best() != nv.best():
        fail("负数与重复值名次不一致")

    # 性质 2：k 的极端取值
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
        fail("并列值应保留重复")
    single = core.TopK(1)
    for v in (7, 2, 9, 4, 9):
        single.push(v)
    if single.best() != [9]:
        fail("k=1 时应为最大值")
    try:
        core.TopK(-1)
        fail("负名次数应报错")
    except ValueError:
        pass

    # 性质 3：两块之间再问一次不影响后续
    t = core.TopK(4)
    t.push_block([1, 8, 3])
    t.best()
    t.push_block([9, 2])
    if t.best() != [9, 8, 3, 2]:
        fail("中途取名次改变了状态")

    # 性质 4：两项预算（隐藏规模与名次数）
    k = 64
    bs = cases.blocks(80, 400, 777, 10 ** 9)
    want = cases.NaiveTopK(k)
    for b in bs:
        want.push_block(b)
    want = want.best()
    tracemalloc.start()
    cur0 = tracemalloc.get_traced_memory()[0]
    tracemalloc.reset_peak()
    got_t = drive(core.TopK, k, bs)
    cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if got_t.best() != want:
        fail("预算用例名次不对")
    if peak - cur0 > 3 * k * 100:
        fail("常驻内存 %d 字节超过 k 的 3 倍量级（%d 字节）" % (peak - cur0, 3 * k * 100))
    t_base = fastest(lambda: drive(cases.NaiveTopK, k, bs), 2)
    t_mine = fastest(lambda: drive(core.TopK, k, bs), 2)
    if t_mine * 8.0 > t_base:
        fail("加速只有 %.1f 倍（基准 %.2f ms，本实现 %.2f ms）"
             % (t_base / t_mine, t_base * 1e3, t_mine * 1e3))

    print("OK topk base=%.1fms mine=%.2fms speedup=%.1fx peak=%dB cap=%dB"
          % (t_base * 1e3, t_mine * 1e3, t_base / t_mine, peak - cur0, 3 * k * 100))
    sys.exit(0)


if __name__ == "__main__":
    main()
