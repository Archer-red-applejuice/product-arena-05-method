# method-writing — 方法与实验章节写作 Skill

把散落的实验记录、配置文件、训练日志、代码与数据说明整理成**写得全/写得准/做得着/说得住**的方法与实验章节。

## 结构

```
SKILL.md             Skill 本体（含硬规则 + 六阶段工作流）
templates/           result.template.json（输出 schema）
scripts/             method.py（scan/verify/export/selftest）+ package_outputs.py
reference/           field_dictionary / method_schema / quality_checklist / troubleshooting
demo/                transformer 完整工作案例（case → result → verification）
examples/            case.example.json
SELF_EVAL.md         自评清单
```

## 用法（评审安装后）

1. 读 `/input/case.json` 取 `output_contract` + `case_id`。
2. `python3 scripts/method.py scan --case /input/case.json --input <材料目录> --work /app/work` 抽取参数/数据集/命令候选（带 `文件名:行号` 溯源）。
3. 按 SKILL.md 六阶段填写 `/app/work/method.json`。
4. `python3 scripts/method.py verify --input /app/work/method.json --work /app/work` → 按 FAIL 修复到 fail=0。
5. `python3 scripts/method.py export --input /app/work/method.json --work /app/work --output /app/output` → 产出 result.json / method.md / param_table.csv / evidence_map.md / reproduction_checklist.md。

## 硬规则（摘要）

不编造数值（抽不到写 null/未报告 + gap）；参数六件套齐全；六节按材料决定（不扩写）；正文与参数表一致（可机器核验）；限制落到具体场景；output_contract 字段全覆盖。
