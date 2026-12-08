
import time

import cases
import core


def drift(a, b):
    return max(abs(x - y) for x, y in zip(a, b)) if a else 0.0


def main():
    for case in ("even", "skewed"):
        parts = cases.window(case)
        finer = cases.refine(parts)
        width = len(parts[0][1])
        t0 = time.perf_counter()
        for _ in range(200):
            core.reset_stats()
            got = core.window_grad(parts)
            st = core.stats()
        dt = (time.perf_counter() - t0) / 200
        print("case=%-7s elems=%3d reads=%3d/%3d peak=%2d/%2d ms=%.4f "
              "drift_refine=%.3e naive_drift_refine=%.3e |naive-now|=%.3e"
              % (case, width * len(parts), st["reads"], int(width * len(parts) * 1.6),
                 st["peak"], int(width * 1.6), dt * 1e3,
                 drift(got, core.window_grad(finer)),
                 drift(cases.naive_grad(parts), cases.naive_grad(finer)),
                 drift(cases.naive_grad(parts), got)))


if __name__ == "__main__":
    main()
