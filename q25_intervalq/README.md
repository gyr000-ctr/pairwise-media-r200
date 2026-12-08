# q25_intervalq

## 现象与目标

区间表上有大量重叠区间，线上实现按段逐个比较，查询点一多就慢到几毫秒；为了统计命中，它还要把命中的区间下标全攒下来，内存跟着区间规模一起涨。要求相对这一版加速 8 倍以上，峰值内存不超过它的 60%，结果必须与逐个比较完全一致。

## 怎么跑

```bash
cd q25_intervalq && cargo test --release --offline -q
cd q25_intervalq && cargo run --release --offline --bin bench
```

- 所属领域：AI Infra 与底层算法
- 子方向：C/C++/Rust 极限性能优化
- 任务类型：功能开发
- 环境可复现等级：无外部依赖（离线）
