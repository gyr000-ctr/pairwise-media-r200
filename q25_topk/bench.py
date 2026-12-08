
import time
import tracemalloc

import cases
import core

KS = (1, 100, 1000)


def drive(cls, k, bs):
    t = cls(k)
    for b in bs:
        t.push_block(b)
        t.best()
    return t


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
    bs = cases.blocks(240, 125, 11, 10 ** 9)
    total = sum(len(b) for b in bs)
    want = drive(cases.NaiveTopK, 1000, bs).best()
    print("numbers=%d blocks=%d block=%d" % (total, len(bs), len(bs[0])))
    for k in KS:
        meter = cases.Meter()
        t = core.TopK(k)
        for b in cases.tracked(bs, meter):
            t.push_block(b)
        tracemalloc.start()
        tracemalloc.reset_peak()
        base0 = tracemalloc.get_traced_memory()[0]
        t = core.TopK(k)
        for b in bs:
            t.push_block(b)
            t.best()
        peak = tracemalloc.get_traced_memory()[1] - base0
        tracemalloc.stop()
        tb = fastest(lambda: drive(cases.NaiveTopK, k, bs))
        tm = fastest(lambda: drive(core.TopK, k, bs))
        exact = t.best() == (want if k == 1000 else drive(cases.NaiveTopK, k, bs).best())
        print("k=%-5d base=%7.2fms mine=%7.2fms speedup=%6.1fx peak=%6dB reads=%d/%d exact=%s"
              % (k, tb * 1e3, tm * 1e3, tb / tm, peak, meter.reads, total, exact))


if __name__ == "__main__":
    main()
