# 异常与降级（method-writing）

| 异常 | 识别 | 处置 |
|-|-|-|
| 材料缺失（无 config/log/code） | scan 返回 files 为空 | 相关参数列 gaps(type=material_missing)，正文不补造数值，S5 仍导出 |
| 配置与日志冲突 | 同一参数两处取值不一致 | 两处都记，gaps(type=conflict)，正文标注「存在冲突，待作者确认」 |
| 参数无来源 | 参数找不到 quote | gaps(type=author_confirm)，不写死数值 |
| 数据集版本不明 | datasets[].version 为空 | 写「未报告」+ gap，不猜测版本 |
| 脚本 scan 在真实输入下空转 | extracted.json 为空但材料存在 | 手工按 templates/result.template.json 逐字段填 method.json，不跳过 S5 校验 |
| 无法满足 output_contract | 材料不足以填某字段 | result.json 该字段 null + status=blocked + 写原因 |
| 脚本解析失败（JSON 编码） | method.py 读不到文件 | 用 gb18030/latin-1 回退（脚本已内置），再失败手工填 |

## 手工兜底路径（脚本失败时的降级）

1. 仍先读 `/input/case.json` 取 output_contract + case_id。
2. 打开 templates/result.template.json 复制骨架。
3. 逐字段按材料手工填写（引用 quote 必须逐字来自材料）。
4. 运行 `python3 scripts/method.py verify` 校验；按 FAIL 修复到 fail=0。
5. 运行 `python3 scripts/method.py export` 导出。
