
"""公开检查：只验性质与两条预算。"""
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def close(a, b, rel=1e-12):
    scale = abs(b) if b else 1.0
    return abs(a - b) <= rel * scale


def truth(n, step):
    return step * step * n * (n + 1) / 12.0


def run(src):
    m = core.Moments()
    for v in src:
        m.update(v)
    return m


def main():
    # 性质 1：等距构造的无偏方差（真值只由规模与步长决定）
    ramp_got = 0.0
    ramp_reads = 0
    for case in ("ramp", "deep", "wide"):
        n, step = cases.shape(case)
        src = cases.sample(case)
        m = run(src)
        want = truth(n, step)
        got = m.variance()
        if not close(got, want, 1e-12):
            fail("case=%s 方差 %.17g 与真值 %.17g 相对误差 %.2e"
                 % (case, got, want, abs(got - want) / want))
        if m.count() != n:
            fail("case=%s 观测数 %d != %d" % (case, m.count(), n))
        if src.reads > n * 1.2:
            fail("case=%s 读了 %d 个元素，超过 %d 的 1.2 倍" % (case, src.reads, n))
        if case == "ramp":
            ramp_got = got
            ramp_reads = src.reads

    # 性质 1b：换一个未公开的偏移种子，数据不同但真值不变
    for case, seed in (("ramp", 13), ("deep", 5)):
        n, step = cases.shape(case)
        src = cases.sample(case, seed)
        got = run(src).variance()
        want = truth(n, step)
        if not close(got, want, 1e-12):
            fail("case=%s seed=%d 方差 %.17g 与真值 %.17g 相对误差 %.2e"
                 % (case, seed, got, want, abs(got - want) / want))
        if src.reads > n * 1.2:
            fail("case=%s seed=%d 读了 %d 个元素，超过 %d 的 1.2 倍"
                 % (case, seed, src.reads, n))

    # 性质 2：手算样例
    m = run(iter([1.0, 2.0, 3.0, 4.0]))
    if not close(m.variance(), 5.0 / 3.0, 1e-12):
        fail("1..4 的无偏方差应为 5/3，实际 %.17g" % m.variance())
    m = run(iter([2.0, 3.0]))
    if not close(m.variance(), 0.5, 1e-12):
        fail("两点样例应为 0.5，实际 %.17g" % m.variance())
    m = run(iter([7.5] * 6))
    if m.variance() != 0.0:
        fail("常数序列方差应为 0，实际 %.17g" % m.variance())
    m = run(iter([-3.0, -1.0, 2.0]))
    if not close(m.variance(), 19.0 / 3.0, 1e-12):
        fail("三点样例应为 19/3，实际 %.17g" % m.variance())

    # 性质 3：中途问一次不影响后续，且与一次性喂完一致
    src = cases.sample("ramp")
    m = core.Moments()
    for i, v in enumerate(src):
        m.update(v)
        if i == 99:
            m.variance()
    if not close(m.variance(), truth(*cases.shape("ramp")), 1e-12):
        fail("中途取名次后结果不再准确")

    # 性质 4：整体缩放平方律
    m = core.Moments()
    for v in cases.sample("wide"):
        m.update(v * 1024.0)
    want = truth(*cases.shape("wide")) * 1024.0 * 1024.0
    if abs(m.variance() - want) > 1e-9 * want:
        fail("缩放后不满足平方律：%.17g 与 %.17g" % (m.variance(), want))

    # 性质 5：少于两个观测报错
    one = core.Moments()
    try:
        one.variance()
        fail("零观测应报错")
    except ValueError:
        pass
    one.update(3.0)
    try:
        one.variance()
        fail("单观测应报错")
    except ValueError:
        pass

    print("OK unbiased ramp=%.12g reads=%d/%d"
          % (ramp_got, ramp_reads, cases.shape("ramp")[0]))
    sys.exit(0)


if __name__ == "__main__":
    main()
