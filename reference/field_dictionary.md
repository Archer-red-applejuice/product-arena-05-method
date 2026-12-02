# 字段字典（method-writing）

## result.json / method.json 顶层

| 字段 | 类型 | 必填 | 说明 |
|-|-|-|-|
| case_id | string | 是 | 从 /input/case.json 复制 |
| status | string | 是 | blocked > source_conflict > insufficient_evidence > partial > ok |
| summary | string | 是 | 3–6 句：问题/方法/设置/主结果/边界 |
| sections | object | 是 | 六类要素，见下 |
| gaps | array | 是 | 缺口清单 |
| limitations | array | 是 | 具体失效场景 |
| uncertainty | array | 否 | 不确定字段与解决方式 |
| verification | object | 是 | 计数：sections/params/datasets/contract/gap 覆盖率 |
| contract_check | array | 是 | output_contract 逐字段覆盖情况 |
| change_log | array | 否 | 修订记录 |

## sections 六类

| 类 | 关键字段 |
|-|-|
| steps | id / input / operation / output / condition |
| setup | train / validation / test / hardware / software / env / seed / repeats |
| params | name / value / unit / target / source / quote（六件套） |
| datasets | name / version / scale / preprocessing / split / random_seed / usage |
| baselines | name / version / budget_match / metric / statistical_method |
| reproducibility | code_version / env / seed / commands / data_access |

## 受控词表

- params[].source：`config | log | code | author_confirm`
- gaps[].type：`material_missing | conflict | author_confirm`
- gaps[].status：`pending | resolved`

## 证据三件套

- `quote`：来源片段逐字引用（可机器复核）。
- `source`：来源类型受控词表。
- `target`：参数作用对象（optimizer/data_loader/trainer/scheduler/global…）。

## 禁用套话（limitations）

「存在一定局限」「存在一定的局限性」「有一定局限」「仍有不足」「存在不足」「may have limitations」「has some limitations」等一律 FAIL。
