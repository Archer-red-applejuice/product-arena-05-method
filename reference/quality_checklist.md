# 质量清单（method-writing，提交前逐项勾）

## 完整性（写得全）
- [ ] steps 每步四字段 input/operation/output/condition 齐全
- [ ] setup 八字段（train/validation/test/hardware/software/env/seed/repeats）齐全
- [ ] params 至少覆盖正文出现的关键超参
- [ ] datasets name/version/scale/split 齐全
- [ ] baselines 有 name/version/budget_match/metric/statistical_method
- [ ] reproducibility 五字段齐全

## 准确性（写得准）
- [ ] 每条 params.value 与 config/log/code 一致
- [ ] params.quote 逐字引用来源
- [ ] 正文数值与 param_table.csv 一致（无「表格写 3e-3、正文写 0.003」）
- [ ] 数据集版本与材料一致（不把 v1/v2 混成一个）

## 可复现（做得着）
- [ ] 训练/评测命令完整
- [ ] 随机种子、依赖、代码版本写全
- [ ] 数据获取方式明确

## 诚实（说得住）
- [ ] 缺口全部进 gaps（type 受控）
- [ ] 冲突两处都记，不单方采信
- [ ] limitations 写具体场景，无套话
- [ ] status 与实际情况一致（不完整标 partial）

## 合同（output_contract）
- [ ] 每个 output_contract 字段都在 result.json 顶层出现
- [ ] 缺失字段显式 null + 原因
- [ ] case_id 正确复制
