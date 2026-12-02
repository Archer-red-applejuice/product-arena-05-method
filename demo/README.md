# 方法与实验章节（demo 示例）

本目录演示 `method-writing` skill 的一个完整工作案例：把 Transformer 图像分类实验的材料整理成方法章节。运行时真实 case 的输入在 `/input/`，本 demo 只作 in-context 结构参考（字段颗粒度与证据三件套），不是评分输入。

## 案例结构

- `case.json` — 输入契约（output_contract 七字段）。
- `result.json` — 完整产出（sections 六类要素 + gaps + limitations + verification + contract_check）。
- `verification.json` — `method.py verify` 的自检输出（fail=0）。
- `method.md` — 渲染成稿。

## 注意（阅读类/写作类共通的粒度纪律）

- 参数逐条落表（name/value/unit/target/source/quote），不合并成一句话。
- 数据集版本、规模、划分比例逐项写，不写「常用数据集」。
- 对照实验写 budget_match 与统计方式，不写「优于基线」就完。
- 缺口（test Top-5 缺失）显式挂 gap，不补造。
