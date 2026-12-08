# q25_streamjson

## 现象与目标

整帧数字数组从上游按任意位置切块送来，切在负号、小数点、指数中间时结果就和一次性喂入对不上，越切越碎错得越多。要求：任意切分下结果与一次性喂入完全一致；同时扫描的字节数不超过输入总长度的 1.2 倍，未定稿缓冲的峰值不超过 128 字节（把整帧攒到最后再解会让峰值直接超标）。

## 怎么跑

```bash
cd q25_streamjson && python check.py          # 验收（功能 + 两条指标）
cd q25_streamjson && python check_extra.py    # 补充验收（切点穷举/折叠路径/边界 fuzz）
cd q25_streamjson && python bench.py          # 只看指标
```

## 字段

- 所属领域：AI Infra 与底层算法
- 子方向：流式解析
- 任务类型：功能开发
- 语言/框架：Python 3
- 环境可复现等级：无外部依赖
