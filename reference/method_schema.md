# 方法与实验章节写作 — 四不变式、结构与核验口径

## 数据流

```
材料(实验记录/config/日志/代码/数据说明)
   │ S0 scripts/method.py scan → work/extracted.json
   │ S1-S4 Agent 写六节 → work/method.json
   ▼
/app/output/{result.json, method.md, param_table.csv, evidence_map.md, reproduction_checklist.md, verification_report.md}
```

## 六类要素（写得全）

| 要素 | 字段 | 关键要求 |
|-|-|-|
| 步骤 | steps[] | 每步 input/operation/output/condition |
| 实验设置 | setup | 训练/验证/测试分开；硬件/软件/env/seed/repeats |
| 参数 | params[] | name/value/unit/target/source/quote |
| 数据集 | datasets[] | name/version/scale/preprocessing/split/seed/usage |
| 对照 | baselines[] | name/version/budget_match/metric/statistical_method |
| 复现与限制 | reproducibility + limitations | code_version/env/commands/data_access；scenario 具体 |

## 参数来源受控词表（写得准）

`config | log | code | author_confirm` —— 无来源的参数必须 author_confirm，不进正文数值。

## 缺口类型受控词表（说得住）

`material_missing | conflict | author_confirm`

## 核验检查项（method.py verify）

| 检查 | 级别 | 说明 |
|-|-|-|
| section_missing（六类） | WARN | 六类要素缺一 |
| step_field_missing | WARN | 步骤 input/operation/output 缺 |
| param_name_value_missing | FAIL | 参数缺名或值 |
| param_source_invalid | FAIL | 来源不在受控词表 |
| param_quote_missing | WARN | 无逐字引用，不可核验 |
| dataset_name/version_missing | FAIL | 数据集名/版本缺失（做得着） |
| dataset_scale/split_missing | WARN | 规模/划分缺失 |
| baseline_budget_match_missing | WARN | 未说明对照是否同预算 |
| reproducibility_seed/commands_missing | WARN | 复现要素缺失 |
| gap_type_invalid | FAIL | 缺口类型非法 |
| limitation_generic | FAIL | 限制用套话（存在一定局限等） |

FAIL 必须修复；WARN 尽量修复。

## 空转套话（说得住的反例）

"存在一定局限 / 存在一定局限性 / 有一定局限 / 仍有不足 / 存在不足 / may have limitations / has some limitations" → 应改为具体失效场景（"图规模 >10^6 且无 GPU 时内存超限"）。

## 四不变式 ↔ 机制对照

| 不变式 | 机制 |
|-|-|
| 写得全 | 六类要素 schema + section_missing 检查 |
| 写得准 | 参数 source 受控词表 + quote 逐字引用 + param_source_invalid FAIL |
| 做得着 | dataset version/scale/split + reproducibility(seed/commands/env) + reproduction_checklist.md |
| 说得住 | gaps(type 受控词表) + limitation_generic FAIL + evidence_map.md 缺口清单 |

## 评分对照（100 + GitHub 5）

实际效果40 / 使用增益25 / 创新增益15 / 可靠体验10 / 生态贡献10 / GitHub5。

## 失败模式

- 只写主干步骤、缺参数/数据/对照/限制 → 写得全失分。
- 补造数值、正文与表格不一致 → 写得准失分。
- 版本/环境/种子/命令缺失 → 做得着失分。
- 缺口不标注、限制套话 → 说得住失分。
- 参数无来源不可追溯 → 可核验失分。
