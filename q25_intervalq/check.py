
"""公开检查：只验性质与两条预算。"""
import sys
import time
import tracemalloc

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def peak_of(fn):
    cur0 = tracemalloc.get_traced_memory()[0]
    tracemalloc.reset_peak()
    out = fn()
    cur, peak = tracemalloc.get_traced_memory()
    return out, peak - cur0


def fastest(fn, reps=3):
    best = None
    for _ in range(reps):
        t0 = time.perf_counter()
        fn()
        dt = time.perf_counter() - t0
        if best is None or dt < best:
            best = dt
    return best


def main():
    # 性质 1：与逐个比较的结果逐个相等（隐藏规模与种子）
    for n, q, span, seed_a, seed_b in ((1500, 170, 130000, 90210, 4711),
                                       (700, 90, 90000, 31, 4242)):
        lows, highs = cases.segments(n, seed_a, span)
        pts = cases.points(q, seed_b, span)
        want = cases.baseline_counts(lows, highs, pts)
        got = core.overlap_counts(lows, highs, pts)
        if got != want:
            for i, (a, b) in enumerate(zip(got, want)):
                if a != b:
                    fail("第 %d 个查询点 %d != %d" % (i, a, b))
            fail("结果长度 %d != %d" % (len(got), len(want)))

    # 性质 2：边界形态
    lows, highs, pts = [0, 5, 5, 9], [10, 5, 12, 9], [0, 5, 6, 9, 10, 100, -3]
    want = cases.baseline_counts(lows, highs, pts)
    if core.overlap_counts(lows, highs, pts) != want:
        fail("退化区间或端点开闭处理不对")
    if core.overlap_counts([1, 2], [3, 4], []) != []:
        fail("空查询应返回空")
    if core.overlap_counts([], [], [1, 2, 2]) != [0, 0, 0]:
        fail("空区间表应全零")
    dup = core.overlap_counts([1], [10], [3, 3, 3, 3])
    if dup != [1, 1, 1, 1]:
        fail("重复查询点结果不一致")
    try:
        core.overlap_counts([1, 2], [3], [1])
        fail("两列长度不一致应报错")
    except ValueError:
        pass

    # 性质 3：两项预算（隐藏规模）
    n, q, span = 1500, 170, 130000
    lows, highs = cases.segments(n, 90210, span)
    pts = cases.points(q, 4711, span)
    tracemalloc.start()
    base_out, base_peak = peak_of(lambda: cases.baseline_counts(lows, highs, pts))
    got, mine_peak = peak_of(lambda: core.overlap_counts(lows, highs, pts))
    tracemalloc.stop()
    if got != base_out:
        fail("预算用例结果不对")
    if mine_peak > base_peak * 0.6:
        fail("峰值 %d 字节超过基准 %d 字节的 60%%" % (mine_peak, base_peak))
    t_base = fastest(lambda: cases.baseline_counts(lows, highs, pts))
    t_mine = fastest(lambda: core.overlap_counts(lows, highs, pts))
    if t_mine * 8.0 > t_base:
        fail("加速只有 %.1f 倍（基准 %.2f ms，本实现 %.2f ms）"
             % (t_base / t_mine, t_base * 1e3, t_mine * 1e3))

    print("OK intervalq base=%.1fms mine=%.2fms speedup=%.1fx peak=%dB/%dB"
          % (t_base * 1e3, t_mine * 1e3, t_base / t_mine, mine_peak, base_peak))
    sys.exit(0)


if __name__ == "__main__":
    main()
