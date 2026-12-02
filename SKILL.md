---
name: method-writing
description: 方法与实验章节写作。把散落的实验记录、配置文件、训练日志、代码与数据说明整理成可复核、可复现的方法与实验章节：覆盖步骤、实验设置、参数、数据集、对照、复现与限制六类要素；参数取值与来源逐条对齐，缺口与人工确认项显式标注，限制条件落到具体失效场景。Use when a task asks to write or reconstruct the Methods/Experiments section of a paper, build a parameter table, document datasets and baselines, or fill a case output contract from experiment logs, config files, code and data descriptions.
version: 1.0.0
tags:
  - bohrium
  - science
---

# 方法与实验章节写作（写得全/写得准/做得着/说得住）

## 硬规则（违反任何一条都算失败）

1. **先抽取，后写作。** 所有参数、数据集、命令、环境、种子必须来自材料（配置文件/训练日志/代码/数据说明），不得凭记忆或常识补写；脚本 `scan` 抽出的候选必须逐条核对后再进正文。
2. **不编造数值。** 抽不到的数值一律写 `null` 或「未报告」，并列入 `gaps`（type=`material_missing` 或 `author_confirm`）；禁止为段落顺畅补造数字、版本、随机种子、规模、划分比例。
3. **参数六件套一个不能少。** 每条参数必须有 `name/value/unit/target/source/quote`；`source` 受控 `config|log|code|author_confirm`；`quote` 逐字引用来源片段（可机器复核）。日志里逐 epoch 的 loss/accuracy 等运行指标是结果不是超参，不进参数表（写进 `setup`/`steps` 的结果说明）；只有决定复现结果、需逐字引用的日志值（如 `best_val_top1`、最终 `seed`、`device`）才作 `source=log` 入参数表。
4. **六节按材料决定。** `steps/setup/params/datasets/baselines/reproducibility` 六节由具体材料决定是否适用：材料支持的节写满，并把每个数值/参数溯源到材料文件行（`文件名:行号`）；材料不支持的节显式写「不适用/未报告」并挂 gap（type=`material_missing`）。禁止为凑齐六节凭空扩写或补造数值。
5. **数据集写全。** 名称/版本/规模/预处理/划分比例/随机方式/各子集用途逐项填；版本不明写「未报告」，禁止把两个版本混成一个。
6. **正文与表格一致（可机器核验）。** 参数表每条取值必须能在正文找到同值（`verify` 报 `param_not_in_body` 即失败）；正文自由叙述里出现的数值必须能追溯到参数/数据集/设置/对照/复现/限制任一结构化节（否则 `verify` 报 `body_unsourced_number`）。不一致以材料为准，修材料不修正文。
7. **对照可比较。** 每个 baseline 写清对象及版本、对照条件是否同预算（`budget_match`）、评价指标与统计方式；没有可比性就写「不可比」并说明。
8. **限制落到具体场景。** `limitations[].scenario` 写具体失效条件（如「当图规模 >10^6 且无 GPU 时」），禁用「存在一定局限」「仍有不足」等套话。
9. **合同字段一个不能少。** `output_contract` 全部字段都出现在 `result.json`（缺失/空 → `verify` 报 `contract_field_missing` FAIL，exit 1）；材料不支持时诚实写「未报告（材料未提供 X）」+ gap，不得整字段省略。
10. **状态诚实。** 材料缺失/冲突/参数无来源都要在 `gaps`/`status` 里体现；产出不完整就标 `partial`，不谎报 `ok`。

## 1. 适用场景

把零散的实验材料（实验记录、config 文件、训练日志、代码、数据说明）整理成有序、可执行、可复核的方法与实验章节。四个不变式：

- **写得全**：关键步骤、实验设置、参数、数据集与划分、对照与重复次数都写到，不只留能读通的主干。
- **写得准**：参数取值、数据集版本与划分、训练与评测条件与配置文件/日志/代码一致，不为段落顺畅补造数值。
- **做得着**：读者能按章节步骤与参数复做实验，版本、环境、随机种子、命令给全。
- **说得住**：材料缺口与不确定处显式标出并交作者确认，限制条件指向具体失效场景而非套话。

## 2. 输入契约

先读 `/input/case.json`，确认 `output_contract` 字段名与 `case_id`。输入材料（逐一遍历，`source_id` 优先级：配置文件 → 训练日志 → 代码 → 数据说明）：

- 事实底稿 / 实验记录（散落步骤、观测、数值）。
- 配置文件（yaml/toml/json：参数取值、数据路径、随机种子）。
- 训练/评测日志（loss、指标、运行环境、命令）。
- 代码（版本、依赖、数据划分逻辑）。
- 数据说明（数据集名称、版本、规模、预处理、划分）。

**口径纪律**：所有数值必须能从材料追溯；找不到来源的数值一律不进正文，改列入 gaps（status=author_confirm）。同篇内条件/样本/数值不得合成一个结论。

**脚本 CLI（S0/S5 零模型请求）**：`--skill-dir` 缺省取环境变量 `SKILL_DIR`，再退到脚本上级目录；`--work` 缺省取 `WORK_DIR` 再退到 `/app/work`；`--output` 缺省取 `OUT_DIR` 再退到 `/app/output`。三处均可用显式参数覆盖，便于在任意输入/输出路径下复用（不再是写死 `/app/work`）。本机无 `python3` 时改用 `python`；非容器环境务必用显式 `--input/--work/--output` 指向真实路径（如 `python scripts/method.py scan --case /input/case.json --input <材料目录> --work <工作目录>`）。四个子命令：`scan`/`verify`/`export`/`selftest`（`selftest` 语义见 §10）。

## 3. 工作流（六阶段）

**S0 抽取（脚本零模型请求）**：运行 `python3 scripts/method.py scan --case /input/case.json --input <材料目录> --work /app/work` 扫描材料，把可程序化抽取的参数/数据集/命令/种子/缺口候选写入 `/app/work/extracted.json`（每个候选带 `source`、`quote`、`file`、`line`，quote 为 `文件名:行号 原文` 格式，可定位回材料行）。写 `/app/work/case_id.txt` 存 case_id，`/app/work/contract.json` 存 output_contract。

**S1 写步骤**：把散落记录整理成有序可执行步骤，每步四字段 `input/operation/output/condition`（判断条件如「loss 未收敛则调大 lr」），不把多步压成一句。

**S2 写设置与参数**：分开训练/验证/测试流程；写清硬件、软件版本、运行环境、随机种子、重复次数；生成参数表（name/value/unit/target/source/quote），正文数值与表格对齐。

**S3 写数据与对照**：数据集名称+版本+规模+预处理+划分比例+随机方式+各子集用途；对照写清基线对象及版本、对照条件是否同预算、评价指标与统计方式。

**S4 写复现与限制**：复现清单（代码版本/环境/命令/数据获取）；限制条件落到具体失效场景与适用范围。

**S5 校验导出（脚本零模型请求）**：运行 `python3 scripts/method.py verify --input /app/work/method.json --work /app/work`（校验后按 FAIL 修复，退出码 0=过 / 1=有 FAIL），再 `python3 scripts/method.py export --input /app/work/method.json --work /app/work --output /app/output` 生成产物。Agent 只在 S1–S4 与修复时调用模型。

产出汇总 `/app/work/method.json`（结构见 `templates/result.template.json` 与 `reference/method_schema.md`）。

## 4. 结构数据（method.json 顶层，与 templates/result.template.json 一致）

```json
{
  "case_id": "...",
  "sections": {
    "steps": [{"id":"s1","input":"","operation":"","output":"","condition":""}],
    "setup": {"train":"","validation":"","test":"","hardware":"","software":"","env":"","seed":"","repeats":""},
    "params": [{"name":"learning_rate","value":"1e-3","unit":"","target":"optimizer","source":"config","quote":"config.yaml:3 lr=1e-3"}],
    "datasets": [{"name":"","version":"","scale":"","preprocessing":"","split":"","random_seed":"","usage":""}],
    "baselines": [{"name":"","version":"","budget_match":true,"metric":"","statistical_method":""}],
    "reproducibility": {"code_version":"","env":"","seed":"","commands":[""],"data_access":""}
  },
  "gaps": [{"item":"","type":"material_missing|conflict|author_confirm","status":"pending|resolved","note":""}],
  "limitations": [{"scenario":"","scope":"","source":""}],
  "evidence": {"params_source_map":{}}
}
```

- `params[].source` 受控词表：`config|log|code|author_confirm`。
- `params[].quote` 逐字引用来源片段（可核验）。
- `gaps[].type` 受控词表：`material_missing|conflict|author_confirm`。
- `limitations[].scenario` 必须写具体失效场景，禁用套话。
- **output_contract 字段值**：把 `case.json` 的 `output_contract` 每个字段的**实际内容**（如 `methods` 成稿文本、`parameter_table` 数组、`dataset_description` 文本）作为 method.json 顶层同名字段写入；`export` 会原样并入 result.json。若某顶层字段漏写/为空，`export` 会从 `sections` 自动推导（methods←steps、experiment_setup←setup、parameter_table←sections.params、dataset_description←datasets、baseline_comparison←baselines、reproducibility←repro、limitations←顶层 limitations），仍空的字段补「未报告（材料未提供 X）」占位，保证 7 字段全交付。不要写 `output_contract` 这个键（那是 schema，不是值）。参考 `demo/transformer/output/result.json` 的顶层字段。

## 5. 输出契约

运行 `python3 scripts/method.py export --input /app/work/method.json --work /app/work --output /app/output` 后，`/app/output/` 生成：

- `result.json`：`output_contract` 全部字段 + `case_id` + `status` + `sections` + `gaps` + `limitations` + `verification`。
- `method.md`：可编辑成稿（六节：步骤/实验设置/参数表/数据集/对照/复现与限制）。
- `param_table.csv`：参数表（name/value/unit/target/source/quote）。
- `evidence_map.md`：每条参数与步骤追溯到材料位置。
- `reproduction_checklist.md`：复现清单。
- `verification_report.md`：`verify` 输出。

`status` 优先级：`blocked > source_conflict > insufficient_evidence > partial > ok`。

## 6. 预算与降级

默认 64 请求/900s/16k token。3 分钟内先落 `method.json` 骨架（六节字段齐全）；时间不足时优先保 S1 步骤与 S5 导出，S3 数据/对照与 S4 复现不可省略（是「写得准/做得着」的硬要求）。脚本段（S0/S5）零模型请求，不计入 Agent 请求预算。

## 7. 异常与降级

| 情况 | 处置 |
|-|-|
| 材料缺失（无 config/log/code） | 相关参数列入 gaps(type=material_missing)，正文不补造数值 |
| 配置与日志冲突 | 两处都记，列入 gaps(type=conflict)，正文标注「存在冲突，待作者确认」 |
| 参数无来源 | 列入 gaps(type=author_confirm)，不写死数值 |
| 数据集版本不明 | 版本写「未报告」，列入 gaps |
| 无法满足 output_contract | result.json status=blocked 并写原因 |
| 脚本 scan 在真实输入下空转 | 手工按第 4 节 schema 逐字段填写 method.json，不跳过 S5 校验 |

## 8. 质量自检（对照评分，≥73 过关）

- 实际效果 40：六节按材料决定（支持的节写满并溯源到文件行，不支持的节显式「不适用/未报告」+gap）；参数/数据集/条件与材料一致；每条参数可追溯；缺口可复核。
- 使用增益 25：脚本 scan/verify/export 零模型请求；参数表与复现清单直接复用。
- 创新增益 15：从代码/配置/日志抽取要素 → 对齐正文 → 发现缺口并追问，而非填空模板。
- 可靠体验 10：更换材料/重复运行稳定；材料缺失/冲突/无来源/版本不明被识别并降级。
- 生态贡献 10：SKILL.md + 脚本 + templates(schema/template) + demo + SELF_EVAL + 失败模式。

## 9. 失败模式

- 只写主干步骤、缺参数/数据/对照/限制 → 写得全失分。
- 为段落顺畅补造数值、正文与表格不一致 → 写得准失分。
- 版本/环境/种子/命令缺失 → 做得着失分。
- 缺口不标注、限制用套话 → 说得住失分。
- 参数无来源、无法追溯 → 可核验失分。

## 10. 溯源与一致性自检（脚本可复核）

- `scan` 产出的 `extracted.json` 每个候选带 `file`+`line`+`quote`（`文件名:行号 原文`），参数/数据集/命令/缺口候选均可定位回材料行。
- `verify` 输出 `fail_count`/`warn_count` 与两组口径：
  - `consistency.param_values_in_body` / `params_total`：参数表取值出现在正文的比例（应 100%）；`param_not_in_body` 记 FAIL。
  - `consistency.body_numbers_uncovered`：正文自由叙述中无法追溯到结构化节的数值（应 0）；`body_unsourced_number` 记 WARN。文件行引用（如 `config.yaml:19-32`）在统计前剥离，不算正文数值。
  - `contract.contract_covered` / `contract_total`：`output_contract` 字段被覆盖的比例（应 100%）；缺失/空字段记 `contract_field_missing` FAIL。
- 退出码：`0`=无 FAIL；`1`=有 FAIL（必须修复后再 export）。
- `export` 生成的 `result.json` 顶层含 `case_id` + `output_contract` 全部字段 + `sections` + `gaps` + `limitations` + `evidence` + `status` + `verification`。
- `selftest`（`python3 scripts/method.py selftest`）内置自测：用内置「好/坏」两个样例校验检查器本身，输出 `{"good":{"fail_count":0},"bad":{"fail_count":5},"ok":true}`；退出码 `0`=通过（`good.fail_count==0` 且 `bad.fail_count>=5`，即好样例不误报、坏样例至少被抓出 5 个 FAIL）。改完 `method.py` 后先跑它确认检查器未退化，再跑 S0/S5。
