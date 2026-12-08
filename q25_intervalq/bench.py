
import time
import tracemalloc

import cases
import core


def peak_of(fn):
    cur0 = tracemalloc.get_traced_memory()[0]
    tracemalloc.reset_peak()
    out = fn()
    cur, peak = tracemalloc.get_traced_memory()
    return out, peak - cur0


def main():
    n, q, span = 1200, 150, 100000
    lows, highs = cases.segments(n, 101, span)
    pts = cases.points(q, 202, span)
    t0 = time.perf_counter()
    want = cases.baseline_counts(lows, highs, pts)
    tb = time.perf_counter() - t0
    tracemalloc.start()
    a, pb = peak_of(lambda: cases.baseline_counts(lows, highs, pts))
    got, pk = peak_of(lambda: core.overlap_counts(lows, highs, pts))
    tracemalloc.stop()
    t0 = time.perf_counter()
    core.overlap_counts(lows, highs, pts)
    tm = time.perf_counter() - t0
    print("segments=%d points=%d agree=%s base=%.2fms mine=%.2fms speedup=%.1fx "
          "base_peak=%dB mine_peak=%dB ratio=%.0f%%"
          % (n, q, got == want, tb * 1e3, tm * 1e3, tb / tm, pb, pk, 100.0 * pk / pb))


if __name__ == "__main__":
    main()
