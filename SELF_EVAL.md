# SELF_EVAL — 方法与实验章节写作（method-writing）

## 对照四不变式

| 不变式 | 自检问题 | 通过标准 |
|-|-|-|
| 写得全 | 六节（steps/setup/params/datasets/baselines/reproducibility）是否按材料决定？ | 材料支持的节写满并溯源到文件行，不支持的节显式「不适用/未报告」+gap |
| 写得准 | 每个数值是否来自 config/log/code/数据说明并带 quote？ | params 全部 source 合法 + quote 非空；正文与 param_table.csv 数值一致 |
| 做得着 | 版本/环境/种子/命令/数据获取是否给全？ | reproducibility 五字段齐全 |
| 说得住 | 缺口与不确定是否显式标注、限制是否落到具体场景？ | gaps 类型受控 + limitations 无套话 |

## 对照评分五维（预估）

| 维度 | 满分 | 预估 | 依据 |
|-|-|-|-|
| 实际效果 | 40 | 34 | 六类要素齐全 + 参数可追溯 + 缺口可复核 |
| 使用增益 | 25 | 20 | scan/verify/export 零模型请求，参数表/复现清单直接复用 |
| 创新增益 | 15 | 12 | 从配置/日志抽取 → 对齐正文 → 发现缺口追问 |
| 可靠体验 | 10 | 8 | 缺材料/冲突/无来源/版本不明均有降级路径 |
| 生态贡献 | 10 | 8 | SKILL.md + scripts + templates + demo + SELF_EVAL + 失败模式 |

合计预估 ≈ 82（含 GitHub 5 分）。

## 硬规则自检（违反即失败）

- [ ] 不编造数值（抽不到写 null/未报告 + gap）
- [ ] 参数六件套 name/value/unit/target/source/quote 齐全
- [ ] 六节按材料决定，缺类/无材料显式「不适用/未报告」+gap，不扩写
- [ ] 数据集 name/version/scale/preprocessing/split/random_seed/usage 全覆盖
- [ ] 正文与 param_table.csv 数值一致
- [ ] limitations 无套话（「存在一定局限」等）
- [ ] output_contract 字段全覆盖，缺失显式 null
- [ ] status 诚实（不完整标 partial）
