
"""公开检查：只验性质与两条预算，不含参考实现。"""
import sys

import cases
import core

# 阈值在参考实现之上留 60% 余量
READ_SLACK = 1.6
PEAK_SLACK = 1.6


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def close(a, b, tol=1e-12):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def main():
    # 构造 1：切分方式不影响结果（6 段与 12 段、样本数对半拆）
    for case in ("even", "mixed", "skewed", "ragged"):
        parts = cases.window(case)
        if not close(core.window_grad(parts), core.window_grad(cases.refine(parts)), 1e-12):
            fail("case=%s 把每段对半拆开之后结果变了" % case)

    # 构造 2：手算样例与退化输入
    if not close(core.window_grad([(2, [1.0, 2.0]), (1, [4.0, 5.0])]), [2.0, 3.0], 1e-12):
        fail("两段加权手算不符")
    if not close(core.window_grad([(9, [10.0]), (1, [0.0])]), [9.0], 1e-12):
        fail("样本数 9:1 时应偏向大段")
    if core.window_grad([]) != []:
        fail("空窗口应返回空")
    parts = cases.window("mixed")
    extra = [(0, [1e6] * len(parts[0][1]))] + list(parts)
    if not close(core.window_grad(extra), core.window_grad(parts), 1e-12):
        fail("样本数为 0 的段被算进去了")
    if not close(core.window_grad([(0, [1.0]), (0, [2.0])]), [0.0], 1e-12):
        fail("全零样本数应返回零")
    try:
        core.window_grad([(2, [1.0]), (1, [1.0, 2.0])])
        fail("窗口内梯度长度不一致应报错")
    except ValueError:
        pass
    try:
        core.window_grad([(-1, [1.0])])
        fail("负样本数应报错")
    except ValueError:
        pass

    # 构造 3：两条预算（参考实现之上留 60% 余量）
    for case in ("even", "mixed", "skewed", "ragged"):
        parts = cases.window(case)
        width = len(parts[0][1])
        core.reset_stats()
        core.window_grad(parts)
        st = core.stats()
        elems = width * len(parts)
        if st["reads"] > elems * READ_SLACK:
            fail("case=%s 读数 %d 超过元素总数 %d 的 %.1f 倍"
                 % (case, st["reads"], elems, READ_SLACK))
        if st["peak"] > width * PEAK_SLACK:
            fail("case=%s 峰值工作集 %d 超过单条梯度长度 %d 的 %.1f 倍"
                 % (case, st["peak"], width, PEAK_SLACK))

    print("OK gradalign reads=%d/%d peak=%d/%d"
          % (st["reads"], int(width * len(parts) * READ_SLACK),
             st["peak"], int(width * PEAK_SLACK)))
    sys.exit(0)


if __name__ == "__main__":
    main()
