
import time

import cases
import core


def main():
    for kind, n, seed in (("plain", 600, 5), ("mixed", 400, 91)):
        data = cases.payload(kind, n, seed)
        for pattern in ("whole", "small", "bytes"):
            st = core.NumberStream()
            t0 = time.perf_counter()
            for piece in cases.chunks(data, pattern, 11):
                st.feed(piece)
            dt = time.perf_counter() - t0
            s = st.stats()
            print("kind=%-6s pattern=%-5s bytes=%5d values=%3d scanned=%5d peak=%2d ms=%.4f"
                  % (kind, pattern, len(data), len(st.values()), s["scanned"], s["peak"], dt * 1e3))


if __name__ == "__main__":
    main()
