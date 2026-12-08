
import time
import tracemalloc

import cases
import core


def drive(cls, k, bs):
    t = cls(k)
    for b in bs:
        t.push_block(b)
        t.best()
    return t


def main():
    for count, size, k in ((60, 500, 100), (80, 400, 64)):
        bs = cases.blocks(count, size, 11, 10 ** 9)
        t0 = time.perf_counter()
        drive(cases.NaiveTopK, k, bs)
        tb = time.perf_counter() - t0
        tracemalloc.start()
        cur0 = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        t1 = time.perf_counter()
        drive(core.TopK, k, bs)
        tm = time.perf_counter() - t1
        cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print("numbers=%d blocks=%d k=%d base=%.2fms mine=%.2fms speedup=%.1fx "
              "mine_peak=%dB cap=%dB"
              % (count * size, count, k, tb * 1e3, tm * 1e3, tb / tm, peak - cur0, 3 * k * 100))


if __name__ == "__main__":
    main()
