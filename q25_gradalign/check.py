
"""公开检查：只验性质与预算。"""
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def close(a, b, tol=1e-12):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def main():
    # 性质 1：标注的样本数放大 N 倍 == 真把这段重复 N 次
    for case in ("even", "mixed", "skewed"):
        parts = cases.window(case)
        for at in (0, len(parts) - 1):
            a = core.window_grad(cases.restamp(parts, at, 9))
            b = core.window_grad(cases.repeat(parts, at, 9))
            if not close(a, b, 1e-12):
                fail("case=%s 第 %d 段标成 9 倍与真重复 9 次不一致" % (case, at))

    # 性质 2：把一段拆成两段（样本数对半、标注均值不变）结果不变
    for case in ("even", "mixed", "skewed", "ragged"):
        parts = cases.window(case)
        if not close(core.window_grad(parts), core.window_grad(cases.refine(parts)), 1e-12):
            fail("case=%s 细分后结果变化" % case)

    # 性质 3：样本数为 0 的段不参与
    parts = cases.window("mixed")
    extra = [(0, [1e6] * len(parts[0][1]))] + list(parts)
    if not close(core.window_grad(extra), core.window_grad(parts), 1e-12):
        fail("样本数为 0 的段被算进去了")

    # 性质 4：顺序无关、样本数等比缩放无关
    parts = cases.window("skewed")
    if not close(core.window_grad(list(reversed(parts))), core.window_grad(parts), 1e-12):
        fail("段顺序影响结果")
    scaled = [(n * 7, g) for n, g in parts]
    if not close(core.window_grad(scaled), core.window_grad(parts), 1e-12):
        fail("样本数整体等比缩放影响结果")

    # 性质 5：手算样例（常数在验收侧）
    if not close(core.window_grad([(2, [1.0, 2.0]), (1, [4.0, 5.0])]), [2.0, 3.0], 1e-12):
        fail("两段加权手算不符")
    if not close(core.window_grad([(9, [10.0]), (1, [0.0])]), [9.0], 1e-12):
        fail("样本数 9:1 时应偏向大段")
    if not close(core.window_grad([(3, [5.0]), (1, [5.0])]), [5.0], 1e-12):
        fail("同均值段合并后应不变")
    if core.window_grad([]) != []:
        fail("空窗口应返回空")
    if not close(core.window_grad([(0, [1.0]), (0, [2.0])]), [0.0], 1e-12):
        fail("全零样本数应返回零")

    # 性质 6：两项目标
    for case in ("even", "mixed", "skewed", "ragged"):
        parts = cases.window(case)
        width = len(parts[0][1])
        core.reset_stats()
        core.window_grad(parts)
        st = core.stats()
        elems = width * len(parts)
        if st["reads"] > elems * 1.2:
            fail("case=%s 读数 %d 超过元素总数 %d 的 1.2 倍" % (case, st["reads"], elems))
        if st["peak"] > width:
            fail("case=%s 峰值工作集 %d 超过单条梯度长度 %d" % (case, st["peak"], width))

    # 性质 7：异常路径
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

    print("OK gradalign reads=%d peak=%d" % (st["reads"], st["peak"]))
    sys.exit(0)


if __name__ == "__main__":
    main()
