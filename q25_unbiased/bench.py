
import time

import cases
import core


def naive(values):
    """线上现有实现：一遍求和、一遍求和平方。"""
    n = len(values)
    s = 0.0
    for v in values:
        s += v
    q = 0.0
    for v in values:
        q += v * v
    return (q - s * s / n) / n


def main():
    for case in ("four", "ramp", "deep", "wide"):
        n, step = cases.shape(case)
        want = step * step * n * (n + 1) / 12.0
        src = cases.sample(case)
        m = core.Moments()
        t0 = time.perf_counter()
        for v in src:
            m.update(v)
        dt = time.perf_counter() - t0
        got = m.variance()
        values = list(cases.sample(case))
        bad = naive(values)
        print("case=%-5s n=%4d ms=%.3f reads=%d/%d got=%.6e want=%.6e rel=%.2e "
              "naive=%.6e naive_ratio=%.3g"
              % (case, n, dt * 1e3, src.reads, n, got, want, abs(got - want) / want,
                 bad, bad / want if want else 0.0))


if __name__ == "__main__":
    main()
