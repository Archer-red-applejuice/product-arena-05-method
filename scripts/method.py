#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""方法与实验章节写作 Skill 的确定性辅助脚本。

子命令（显式参数，所有路径均可显式给出）：
  scan    扫描材料目录，抽取参数/数据集/命令候选 + 缺失项 -> work/extracted.json
          scan --case /input/case.json --input <material_dir> --work /app/work
  verify  校验 work/method.json 的结构、正文↔参数表一致性、合同覆盖 -> 打印 JSON 报告
          verify --input /app/work/method.json --work /app/work
  export  把 work/method.json 渲染为 output 产物
          export --input /app/work/method.json --work /app/work --output /app/output
  selftest  内置自测（无参）

脚本段零模型请求，不消耗 Agent 的请求预算。每个抽取候选带 file:line 定位，
quote 形如 "<relpath>:<lineno> <该行原文>"，可机器复核。
"""
import argparse
import csv
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

PARAM_KEYS = ["name", "value", "unit", "target", "source", "quote"]
PARAM_SOURCES = {"config", "log", "code", "author_confirm"}
GAP_TYPES = {"material_missing", "conflict", "author_confirm"}
SECTION_KEYS = ["steps", "setup", "params", "datasets", "baselines", "reproducibility"]
GENERIC_LIMITATION = ("存在一定局限", "存在一定的局限性", "有一定局限", "仍有不足", "存在不足",
                      "有一定的局限性", "may have limitations", "has some limitations",
                      "has limitations", "may not be optimal")

CONFIG_EXTS = {".yaml", ".yml", ".toml", ".json", ".cfg", ".ini", ".conf", ".config"}
LOG_EXTS = {".log", ".txt", ".out"}
CODE_EXTS = {".py", ".sh"}

# numeric param: name = 123 / name: 3e-3 / name=1e-3
CONFIG_NUM_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_.\-]*)\s*[:=]\s*(-?[\d.]+(?:[eE][+-]?\d+)?)")
# string param: name = adamw / name: "vit_base"
CONFIG_STR_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_.\-]*)\s*[:=]\s*(\"[^\"]+\"|'[^']+'|[A-Za-z][A-Za-z0-9_.\-\/]+)\s*(?:$|#|\s)")
# numeric token (for body<->table consistency)
NUM_TOKEN_RE = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
# command line (log or code)
CMD_LINE_RE = re.compile(r"(?:^|[^A-Za-z0-9_])(?:python3?|pip3?|conda|bash|sh|\./)\b", re.IGNORECASE)

# file:line citation, e.g. "config.yaml:19-32" or "data.md:12,15" — stripped before reverse number scan
FILE_LINE_CIT_RE = re.compile(r"[A-Za-z0-9_./-]+\.(?:yaml|yml|log|txt|md|json|toml|py|sh|cfg|ini|conf|config|out|xml|csv)\s*:\s*[\d,\s-]+")

DS_FIELDS = ["name", "version", "scale", "preprocessing", "split", "random_seed", "usage"]
# dataset name candidates (lowercased substring match on data-description text)
DS_NAME_RE = re.compile(
    r"\b(ImageNet-?1k|ILSVRC-?2012|CIFAR-?(10|100)|MNIST|Fashion-?MNIST|"
    r"COCO|Pascal\s*VOC|SQuAD\s*[0-9.]*|GLUE|SuperGLUE|WMT[0-9]*|"
    r"LibriSpeech|WikiText-?[0-9]*|Penn\s*Treebank|PTB|"
    r"CommonCrawl|Wikipedia|BookCorpus|OpenWebText|The\s*Pile|"
    r"CelebA|ImageNet-?21k|iNaturalist|KITTI|Cityscapes|"
    r"arXiv[0-9.]*|PubMed|CheXpert|MIMIC[-\w]*)\b",
    re.IGNORECASE)
DS_VERSION_RE = re.compile(r"(?:version|v)\s*[:=]?\s*([0-9]+(?:\.[0-9]+)*(?:-[a-zA-Z0-9]+)?|\d{4})", re.IGNORECASE)


def _skill_dir(explicit=None):
    """Resolve skill root: --skill-dir > $SKILL_DIR > dirname(HERE)."""
    if explicit:
        return explicit
    env = os.environ.get("SKILL_DIR")
    if env:
        return env
    return os.path.dirname(HERE)


def _read_json(path, default=None):
    if not path or not os.path.exists(path):
        return default
    raw = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "latin-1"):
        try:
            with io.open(path, "r", encoding=enc) as f:
                raw = f.read()
            break
        except (UnicodeDecodeError, ValueError):
            continue
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return default


def _write_json(path, obj):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2))


def _write_text(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------- scan ----------

def _scan(material_dir):
    found = {"files": [], "params": [], "commands": [], "datasets": [], "gap_candidates": []}
    if not material_dir or not os.path.isdir(material_dir):
        return found
    all_text_lower = []
    for root, _dirs, files in os.walk(material_dir):
        for fn in sorted(files):
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, material_dir).replace(os.sep, "/")
            found["files"].append(rel)
            low = fn.lower()
            ext = os.path.splitext(low)[1]
            try:
                with io.open(p, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except (OSError, ValueError):
                continue
            all_text_lower.append(text.lower())

            # parameters from config/log/code
            if ext in CONFIG_EXTS or ext in LOG_EXTS or ext in CODE_EXTS:
                src = "log" if ext in LOG_EXTS else ("code" if ext in CODE_EXTS else "config")
                for lineno, line in enumerate(text.splitlines(), 1):
                    for m in CONFIG_NUM_RE.finditer(line):
                        found["params"].append({
                            "name": m.group(1), "value": m.group(2),
                            "unit": "", "target": "", "source": src,
                            "file": rel, "line": lineno,
                            "quote": "%s:%d %s" % (rel, lineno, line.strip()),
                        })
                    for m in CONFIG_STR_RE.finditer(line):
                        val = m.group(2).strip("\"'")
                        found["params"].append({
                            "name": m.group(1), "value": val,
                            "unit": "", "target": "", "source": src,
                            "file": rel, "line": lineno,
                            "quote": "%s:%d %s" % (rel, lineno, line.strip()),
                        })

            # command lines from log + code (+ config if a command string appears)
            if ext in LOG_EXTS or ext in CODE_EXTS or ext in CONFIG_EXTS:
                for lineno, line in enumerate(text.splitlines(), 1):
                    if CMD_LINE_RE.search(line):
                        found["commands"].append({
                            "command": line.strip(), "file": rel, "line": lineno,
                        })

            # dataset candidates from data-description / markdown / README
            if ext in (".md", ".markdown", ".txt", ".readme") or "data" in low or "readme" in low:
                seen = set(d["name"].lower() for d in found["datasets"])
                for lineno, line in enumerate(text.splitlines(), 1):
                    for m in DS_NAME_RE.finditer(line):
                        name = m.group(1)
                        if name.lower() in seen:
                            continue
                        seen.add(name.lower())
                        ver = ""
                        vm = DS_VERSION_RE.search(text[m.end():m.end() + 200])
                        if vm:
                            ver = vm.group(1)
                        found["datasets"].append({
                            "name": name, "version": ver or "未报告", "scale": "",
                            "preprocessing": "", "split": "", "random_seed": "", "usage": "",
                            "source": "data_description", "file": rel, "line": lineno,
                            "quote": "%s:%d %s" % (rel, lineno, line.strip()),
                        })

    found["gap_candidates"] = _build_gap_candidates(found, " ".join(all_text_lower))
    return found


def _build_gap_candidates(found, content_lower):
    params = found["params"]
    names = " ".join(p["name"].lower() for p in params)
    datasets = found["datasets"]
    commands = found["commands"]
    nfiles = len(found["files"])
    has_hw = bool(re.search(r"\b(gpu|cuda|cpu|tpu|a100|v100|h100|rtx|nvidia|titan)\b", content_lower))

    def has(sub):
        return sub in names

    probes = [
        ("seed", "random seed (seed/random_seed)",
         has("seed") or has("random_seed") or bool(re.search(r"\bseed\b|\brandom_seed\b", content_lower))),
        ("learning_rate", "learning rate (lr/learning_rate)", has("lr") or has("learning_rate")),
        ("batch_size", "batch size (batch_size)", has("batch")),
        ("epochs", "epochs", has("epoch")),
        ("dataset", "dataset name", len(datasets) > 0),
        ("dataset_version", "dataset version",
         any(d.get("version") and d["version"] != "未报告" for d in datasets)),
        ("split", "train/val/test split ratio", has("split") or any(d.get("split") for d in datasets)),
        ("hardware", "hardware (gpu/cpu)", has_hw),
        ("command", "train/eval command", len(commands) > 0),
    ]
    def anchor_for(key):
        # 缺失项本身无行号，锚定到其“应当出现”的最近宿主文件行（split → 数据集描述）
        if key == "split" and datasets:
            d = datasets[0]
            return d.get("file"), d.get("line")
        return None, None

    gaps = []
    for key, label, ok in probes:
        if not ok:
            g = {
                "item": label, "type": "material_missing",
                "note": "在扫描的 %d 个文件 %s 中未找到 %s" % (nfiles, found["files"], label),
            }
            af, al = anchor_for(key)
            if af is not None:
                g["file"] = af
                g["line"] = al
                g["quote"] = "%s:%d %s（未找到，最近宿主 %s）" % (af, al, label, af)
            gaps.append(g)
    return gaps


# ---------- verify ----------

def _contract_required(contract):
    if not isinstance(contract, dict):
        return []
    req = [k for k, v in contract.items() if isinstance(v, dict) and v.get("required")]
    if req:
        return req
    return list(contract.keys())


def _body_text(doc):
    """Human-readable prose: contract prose fields + rendered sections (excluding params table)."""
    parts = []
    for k in ("methods", "experiment_setup", "dataset_description",
              "baseline_comparison", "reproducibility", "summary"):
        v = doc.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    sections = doc.get("sections", {})
    for st in sections.get("steps", []):
        parts.append(" ".join(str(st.get(f, "")) for f in ("input", "operation", "output", "condition")))
    su = sections.get("setup", {})
    parts.append(" ".join(str(su.get(f, "")) for f in su if su.get(f)))
    for ds in sections.get("datasets", []):
        parts.append(" ".join(str(ds.get(f, "")) for f in DS_FIELDS if ds.get(f)))
    for bl in sections.get("baselines", []):
        parts.append(" ".join(str(bl.get(f, "")) for f in ("name", "version", "budget_match", "metric", "statistical_method") if bl.get(f)))
    repro = sections.get("reproducibility", {})
    parts.append(" ".join(str(repro.get(f, "")) for f in repro if repro.get(f)))
    return "\n".join(p for p in parts if p.strip())


def _prose_text(doc):
    """Free-text contract fields (the narrative the agent wrote)."""
    parts = []
    for k in ("methods", "experiment_setup", "dataset_description",
              "baseline_comparison", "reproducibility", "summary"):
        v = doc.get(k)
        if isinstance(v, str) and v.strip():
            parts.append(v)
    return "\n".join(parts)


def _norm_num(tok):
    try:
        return "%g" % float(tok)
    except (ValueError, TypeError):
        return tok


def _value_in_body(value, body, body_num_norms):
    v = str(value).strip()
    if not v:
        return True
    if v in body:
        return True
    try:
        float(v)
    except ValueError:
        return v.lower() in body.lower()
    return _norm_num(v) in body_num_norms


def _structured_numbers(doc):
    """Numeric tokens across all structured sections (the source of truth)."""
    toks = set()
    sections = doc.get("sections", {}) or {}
    for st in sections.get("steps", []):
        for val in st.values():
            toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(val)))
    for p in sections.get("params", []):
        v = p.get("value")
        if v not in (None, ""):
            toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(v)))
    for ds in sections.get("datasets", []):
        for f in DS_FIELDS:
            toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(ds.get(f, ""))))
    for val in (sections.get("setup", {}) or {}).values():
        toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(val)))
    for bl in sections.get("baselines", []):
        for val in bl.values():
            toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(val)))
    for val in (sections.get("reproducibility", {}) or {}).values():
        toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(val)))
    for lim in doc.get("limitations", []):
        for val in lim.values():
            toks.update(_norm_num(t) for t in NUM_TOKEN_RE.findall(str(val)))
    return toks


def _consistency(doc):
    body = _body_text(doc)
    if not body.strip():
        return {"checked": False, "note": "无正文 prose 字段，跳过正文↔参数表一致性"}
    body_tokens = NUM_TOKEN_RE.findall(body)
    body_num_norms = set(_norm_num(t) for t in body_tokens)
    params = (doc.get("sections", {}) or {}).get("params", [])
    missing = []
    for i, p in enumerate(params):
        v = p.get("value")
        if v in (None, ""):
            continue
        if not _value_in_body(v, body, body_num_norms):
            missing.append("params[%d].%s=%s" % (i, p.get("name"), v))
    # reverse: free-prose numbers not traceable to any structured section
    # (strip file:line citations first, e.g. "config.yaml:19-32", so line refs
    #  aren't mistaken for data values)
    prose_tokens = NUM_TOKEN_RE.findall(FILE_LINE_CIT_RE.sub(" ", _prose_text(doc)))
    covered = _structured_numbers(doc)
    uncovered = sorted({_norm_num(t) for t in prose_tokens if _norm_num(t) not in covered})
    return {
        "checked": True,
        "param_values_total": len(params),
        "param_values_in_body": len(params) - len(missing),
        "param_not_in_body": missing,
        "body_numbers_total": len(prose_tokens),
        "body_numbers_uncovered": len(uncovered),
        "body_numbers_uncovered_list": uncovered,
    }


def _join(parts):
    return "；".join(str(p) for p in parts if p not in (None, ""))


def _derive_contract_fields(doc):
    """推导 output_contract 各字段值：作者显式写的顶层字段优先；缺失/空字段从 sections 推导（无内容则为空）。"""
    sections = doc.get("sections") or {}
    steps = sections.get("steps", [])
    setup = sections.get("setup") or {}
    datasets = sections.get("datasets", [])
    baselines = sections.get("baselines", [])
    repro = sections.get("reproducibility") or {}

    methods_prose = _join(
        "步骤%d：输入 %s；操作 %s；输出 %s；判断条件 %s" % (
            i, st.get("input", ""), st.get("operation", ""), st.get("output", ""), st.get("condition", ""))
        for i, st in enumerate(steps, 1))

    setup_prose = _join(
        "%s：%s" % (label, setup[k])
        for k, label in (("train", "训练流程"), ("validation", "验证流程"), ("test", "测试流程"),
                         ("hardware", "硬件"), ("software", "软件"), ("env", "运行环境"),
                         ("seed", "随机种子"), ("repeats", "重复次数"))
        if setup.get(k))

    datasets_prose = _join(
        "%s：版本 %s；规模 %s；预处理 %s；划分 %s；随机种子 %s；用途 %s" % (
            ds.get("name", ""), ds.get("version", ""), ds.get("scale", ""),
            ds.get("preprocessing", ""), ds.get("split", ""), ds.get("random_seed", ""), ds.get("usage", ""))
        for ds in datasets)

    baselines_prose = _join(
        "%s（版本 %s）：同预算 %s；指标 %s；统计方式 %s" % (
            bl.get("name", ""), bl.get("version", ""), bl.get("budget_match", ""),
            bl.get("metric", ""), bl.get("statistical_method", ""))
        for bl in baselines)

    repro_parts = ["%s：%s" % (label, repro[k])
                   for k, label in (("code_version", "代码版本"), ("env", "环境"), ("data_access", "数据获取"))
                   if repro.get(k)]
    for c in repro.get("commands", []):
        if c:
            repro_parts.append("命令：%s" % c)
    repro_prose = "；".join(str(p) for p in repro_parts if p)

    derived = {
        "methods": methods_prose,
        "experiment_setup": setup_prose,
        "parameter_table": sections.get("params", []),
        "dataset_description": datasets_prose,
        "baseline_comparison": baselines_prose,
        "reproducibility": repro_prose,
        "limitations": doc.get("limitations", []),
    }
    for k, fallback in list(derived.items()):
        v = doc.get(k)
        if v not in (None, "", [], {}):
            derived[k] = v
    return derived


def _contract_check(doc, contract):
    req = _contract_required(contract)
    if not req:
        return {"checked": False, "contract_total": 0, "contract_covered": 0, "missing": []}
    derived = _derive_contract_fields(doc)
    missing = [k for k in req if derived.get(k) in (None, "", [], {})]
    return {
        "checked": True,
        "contract_total": len(req),
        "contract_covered": len(req) - len(missing),
        "missing": missing,
    }


def _verify(doc, contract=None):
    if not isinstance(doc, dict):
        return {
            "fail_count": 1, "warn_count": 0,
            "failures": ["method.json 不是对象"], "warnings": [],
            "consistency": {"checked": False}, "contract": {"checked": False},
        }
    failures = []
    warnings = []

    sections = doc.get("sections") or {}

    for key in SECTION_KEYS:
        if key not in sections:
            warnings.append("section_missing: %s" % key)

    # steps
    for i, st in enumerate(sections.get("steps", [])):
        for f in ("input", "operation", "output"):
            if not st.get(f):
                warnings.append("step_field_missing: steps[%d].%s" % (i, f))

    # params
    for i, prm in enumerate(sections.get("params", [])):
        if not prm.get("name") or prm.get("value") in (None, ""):
            failures.append("param_name_value_missing: params[%d]" % i)
        src = prm.get("source")
        if src not in PARAM_SOURCES:
            failures.append("param_source_invalid: params[%d].source=%r" % (i, src))
        if not prm.get("quote"):
            warnings.append("param_quote_missing: params[%d]" % i)
        # file:line traceability (soft)
        if src in ("config", "log", "code") and not _has_line_locator(prm):
            warnings.append("param_locator_missing: params[%d].%s" % (i, prm.get("name")))

    # datasets
    for i, ds in enumerate(sections.get("datasets", [])):
        if not ds.get("name"):
            failures.append("dataset_name_missing: datasets[%d]" % i)
        if not ds.get("version"):
            failures.append("dataset_version_missing: datasets[%d]" % i)
        if not ds.get("scale"):
            warnings.append("dataset_scale_missing: datasets[%d]" % i)
        if not ds.get("split"):
            warnings.append("dataset_split_missing: datasets[%d]" % i)

    # baselines
    for i, bl in enumerate(sections.get("baselines", [])):
        if not bl.get("name"):
            warnings.append("baseline_name_missing: baselines[%d]" % i)
        if bl.get("budget_match") is None:
            warnings.append("baseline_budget_match_missing: baselines[%d]" % i)

    # reproducibility
    repro = sections.get("reproducibility", {})
    if repro:
        if not repro.get("commands"):
            warnings.append("reproducibility_commands_missing")
    else:
        warnings.append("reproducibility_missing")
    if not (repro.get("seed") or sections.get("setup", {}).get("seed")):
        warnings.append("reproducibility_seed_missing")

    # gaps
    gaps = doc.get("gaps") or []
    for i, g in enumerate(gaps):
        if g.get("type") not in GAP_TYPES:
            failures.append("gap_type_invalid: gaps[%d].type=%r" % (i, g.get("type")))
        if g.get("status") not in ("pending", "resolved"):
            warnings.append("gap_status_invalid: gaps[%d]" % i)

    # limitations
    for i, lim in enumerate(doc.get("limitations", [])):
        sc = lim.get("scenario", "")
        if not sc:
            failures.append("limitation_scenario_missing: limitations[%d]" % i)
        elif sc in GENERIC_LIMITATION:
            failures.append("limitation_generic: limitations[%d]" % i)

    # case_id
    if not doc.get("case_id"):
        warnings.append("case_id_missing")

    # body<->table consistency (hard direction -> failures)
    cons = _consistency(doc)
    if cons.get("checked"):
        for msg in cons.get("param_not_in_body", []):
            failures.append("param_not_in_body: %s" % msg)
        for n in cons.get("body_numbers_uncovered_list", []):
            warnings.append("body_unsourced_number: %s" % n)

    # contract coverage (output_contract 字段缺失/空 = FAIL，交付不完整必须修复)
    cchk = _contract_check(doc, contract)
    if cchk.get("checked"):
        for k in cchk.get("missing", []):
            failures.append("contract_field_missing: %s" % k)
    else:
        warnings.append("contract_schema_missing")

    # contract param table vs sections.params drift
    pt = doc.get("parameter_table")
    if isinstance(pt, list):
        sp = sections.get("params", [])
        if len(pt) != len(sp):
            warnings.append("contract_param_table_drift: parameter_table len=%d vs sections.params len=%d" % (len(pt), len(sp)))

    return {
        "fail_count": len(failures), "warn_count": len(warnings),
        "failures": failures, "warnings": warnings,
        "consistency": cons, "contract": cchk,
    }


def _has_line_locator(prm):
    if prm.get("file") or prm.get("line") is not None:
        return True
    q = prm.get("quote") or ""
    return bool(re.search(r":\d+", q))


# ---------- export ----------

def _md_escape(x):
    return str(x).replace("|", "\\|")


def _export(doc, out, contract=None):
    os.makedirs(out, exist_ok=True)
    sections = doc.get("sections", {})
    case_id = doc.get("case_id", "")

    lines = []
    lines.append("# 方法与实验章节")
    lines.append("")
    lines.append("## 1. 方法步骤")
    for i, st in enumerate(sections.get("steps", []), 1):
        lines.append("- **S%d** 输入：%s；操作：%s；输出：%s；判断条件：%s" % (
            i, st.get("input", ""), st.get("operation", ""), st.get("output", ""), st.get("condition", "")))
    lines.append("")
    lines.append("## 2. 实验设置")
    su = sections.get("setup", {})
    for k, label in (("train", "训练"), ("validation", "验证"), ("test", "测试"),
                     ("hardware", "硬件"), ("software", "软件"), ("env", "运行环境"),
                     ("seed", "随机种子"), ("repeats", "重复次数")):
        if su.get(k):
            lines.append("- **%s**：%s" % (label, su.get(k)))
    lines.append("")
    lines.append("## 3. 参数表")
    lines.append("")
    lines.append("| 参数 | 取值 | 单位 | 作用对象 | 来源 | 引用 |")
    lines.append("|-|-|-|-|-|-|")
    for prm in sections.get("params", []):
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            _md_escape(prm.get("name", "")), _md_escape(prm.get("value", "")),
            _md_escape(prm.get("unit", "")), _md_escape(prm.get("target", "")),
            _md_escape(prm.get("source", "")), _md_escape(prm.get("quote", ""))))
    lines.append("")
    lines.append("## 4. 数据集与划分")
    for ds in sections.get("datasets", []):
        lines.append("- **%s**：版本 %s；规模 %s；预处理 %s；划分 %s；随机种子 %s；用途 %s" % (
            ds.get("name", ""), ds.get("version", ""), ds.get("scale", ""),
            ds.get("preprocessing", ""), ds.get("split", ""), ds.get("random_seed", ""), ds.get("usage", "")))
    lines.append("")
    lines.append("## 5. 对照实验")
    for bl in sections.get("baselines", []):
        lines.append("- **%s**（版本 %s）：同预算 %s；指标 %s；统计方式 %s" % (
            bl.get("name", ""), bl.get("version", ""), bl.get("budget_match", ""),
            bl.get("metric", ""), bl.get("statistical_method", "")))
    lines.append("")
    lines.append("## 6. 复现与限制")
    repro = sections.get("reproducibility", {})
    lines.append("- 代码版本：%s；环境：%s；数据获取：%s" % (
        repro.get("code_version", ""), repro.get("env", ""), repro.get("data_access", "")))
    for c in repro.get("commands", []):
        lines.append("- 命令：`%s`" % c)
    for lim in doc.get("limitations", []):
        lines.append("- 限制：%s（适用范围：%s；来源：%s）" % (
            lim.get("scenario", ""), lim.get("scope", ""), lim.get("source", "")))
    method_md = "\n".join(lines)
    _write_text(os.path.join(out, "method.md"), method_md)

    # param_table.csv
    with io.open(os.path.join(out, "param_table.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "value", "unit", "target", "source", "quote"])
        for prm in sections.get("params", []):
            w.writerow([prm.get("name", ""), prm.get("value", ""), prm.get("unit", ""),
                        prm.get("target", ""), prm.get("source", ""), prm.get("quote", "")])

    # evidence_map.md (file:line traceability)
    em = ["# 证据映射", ""]
    for i, prm in enumerate(sections.get("params", []), 1):
        em.append("- 参数 %d：%s=%s（来源 %s，定位 `%s`）" % (
            i, prm.get("name", ""), prm.get("value", ""), prm.get("source", ""), prm.get("quote", "")))
    em.append("")
    em.append("## 命令")
    for c in repro.get("commands", []):
        em.append("- `%s`" % c)
    em.append("")
    em.append("## 缺口与人工确认项")
    for g in doc.get("gaps", []):
        em.append("- [%s] %s（状态 %s）：%s" % (g.get("type", ""), g.get("item", ""), g.get("status", ""), g.get("note", "")))
    _write_text(os.path.join(out, "evidence_map.md"), "\n".join(em))

    # reproduction_checklist.md
    rc = ["# 复现清单", ""]
    repro = sections.get("reproducibility", {})
    rc.append("- 代码版本：%s" % repro.get("code_version", ""))
    rc.append("- 环境：%s" % repro.get("env", ""))
    rc.append("- 数据获取：%s" % repro.get("data_access", ""))
    rc.append("- 随机种子：%s" % (sections.get("setup", {}).get("seed", "")))
    rc.append("")
    rc.append("## 命令")
    for c in repro.get("commands", []):
        rc.append("```")
        rc.append(c)
        rc.append("```")
    _write_text(os.path.join(out, "reproduction_checklist.md"), "\n".join(rc))

    # result.json — carry every top-level field the agent wrote (incl.
    # output_contract field VALUES), then add status + verification.
    v = _verify(doc, contract)
    gaps = doc.get("gaps", [])
    status = "ok"
    if doc.get("blocked_reason"):
        status = "blocked"
    elif not doc.get("case_id") or not any(sections.get(k) for k in SECTION_KEYS):
        status = "insufficient_evidence"
    elif any(g.get("type") == "conflict" for g in gaps):
        status = "source_conflict"
    elif any(g.get("type") == "material_missing" for g in gaps):
        status = "partial"
    result = dict(doc)  # carry top-level fields (methods/experiment_setup/... values)
    _empty_mark = {
        "methods": "未报告（材料未提供方法步骤）",
        "experiment_setup": "未报告（材料未提供实验设置）",
        "parameter_table": [],
        "dataset_description": "未报告（材料未提供数据集）",
        "baseline_comparison": "未报告（材料未提供对照实验）",
        "reproducibility": "未报告（材料未提供复现信息）",
        "limitations": [],
    }
    for k, val in _derive_contract_fields(doc).items():
        result[k] = val if val not in (None, "", [], {}) else _empty_mark[k]
    result["case_id"] = case_id
    result["status"] = status
    result["sections"] = sections
    result["gaps"] = gaps
    result["limitations"] = doc.get("limitations", [])
    result["evidence"] = doc.get("evidence", {})
    result["verification"] = {
        "sections_total": len(SECTION_KEYS),
        "sections_complete": sum(1 for k in SECTION_KEYS if sections.get(k)),
        "params_total": len(sections.get("params", [])),
        "params_sourced": sum(1 for p in sections.get("params", []) if p.get("source") in PARAM_SOURCES),
        "params_unsourced": sum(1 for p in sections.get("params", []) if p.get("source") not in PARAM_SOURCES),
        "params_with_line": sum(1 for p in sections.get("params", []) if _has_line_locator(p)),
        "datasets_total": len(sections.get("datasets", [])),
        "datasets_versioned": sum(1 for d in sections.get("datasets", []) if d.get("version")),
        "baselines_total": len(sections.get("baselines", [])),
        "gap_total": len(gaps),
        "gap_resolved": sum(1 for g in gaps if g.get("status") == "resolved"),
        "contract_total": v["contract"].get("contract_total", 0),
        "contract_covered": v["contract"].get("contract_covered", 0),
        "consistency": v["consistency"],
        "fail_count": v["fail_count"],
        "warn_count": v["warn_count"],
    }
    result.pop("output_contract", None)  # output_contract is schema, not a value
    _write_json(os.path.join(out, "result.json"), result)

    _write_text(os.path.join(out, "verification_report.md"),
                "# 校验报告\n\nfail=%d warn=%d\n\n## failures\n%s\n\n## warnings\n%s\n" % (
                    v["fail_count"], v["warn_count"], "\n".join(v["failures"]), "\n".join(v["warnings"])))

    return {"ok": True, "status": status, "fail_count": v["fail_count"],
            "warn_count": v["warn_count"], "params": len(sections.get("params", [])),
            "datasets": len(sections.get("datasets", [])),
            "baselines": len(sections.get("baselines", [])),
            "contract_covered": v["contract"].get("contract_covered", 0),
            "contract_total": v["contract"].get("contract_total", 0)}


# ---------- selftest ----------

def _selftest():
    good = {
        "case_id": "case-001",
        "methods": "使用 AdamW 优化器，学习率 lr=1e-3，共 30 个 epoch。",
        "experiment_setup": "训练 80%，验证 10%，测试 10%；硬件 A100；随机种子 42，重复 5 次。",
        "dataset_description": "CIFAR-10 数据集，规模 60000，划分 80/10/10。",
        "baseline_comparison": "对照 GCN，指标 accuracy。",
        "reproducibility": "代码 v1.0，命令 python train.py。",
        "sections": {
            "steps": [{"id": "s1", "input": "raw data", "operation": "preprocess", "output": "tensor", "condition": "shape check"}],
            "setup": {"train": "80%", "validation": "10%", "test": "10%", "hardware": "A100",
                      "software": "PyTorch 2.0", "env": "cuda11.8", "seed": "42", "repeats": "5"},
            "params": [{"name": "learning_rate", "value": "1e-3", "unit": "", "target": "optimizer",
                        "source": "config", "quote": "config.yaml:3 lr=1e-3"},
                       {"name": "epochs", "value": "30", "unit": "", "target": "training",
                        "source": "config", "quote": "config.yaml:7 epochs=30"}],
            "datasets": [{"name": "CIFAR-10", "version": "v1", "scale": "60000", "preprocessing": "normalize",
                          "split": "80/10/10", "random_seed": "42", "usage": "train"}],
            "baselines": [{"name": "GCN", "version": "2.0", "budget_match": True, "metric": "accuracy",
                           "statistical_method": "5-run mean"}],
            "reproducibility": {"code_version": "v1.0", "env": "requirements.txt",
                                "commands": ["python train.py"], "data_access": "URL"},
        },
        "gaps": [{"item": "dataset license", "type": "author_confirm", "status": "pending", "note": "not in materials"}],
        "limitations": [{"scenario": "图规模 >10^6 且无 GPU 时 OOM", "scope": "large graphs", "source": "log"}],
        "evidence": {"params_source_map": {}},
    }
    bad = json.loads(json.dumps(good))
    del bad["sections"]["datasets"][0]["version"]          # dataset_version_missing -> FAIL
    bad["sections"]["params"][0]["source"] = "unknown"     # param_source_invalid -> FAIL
    bad["gaps"][0]["type"] = "???"                          # gap_type_invalid -> FAIL
    bad["limitations"][0]["scenario"] = "存在一定局限"       # limitation_generic -> FAIL
    bad["methods"] = "使用 AdamW 优化器，共 30 个 epoch。"     # 删掉 lr=1e-3 -> param_not_in_body -> FAIL

    gv = _verify(good)
    bv = _verify(bad)
    ok = (gv["fail_count"] == 0) and (bv["fail_count"] >= 5)
    report = {"good": gv, "bad": bv, "ok": ok}
    print(json.dumps(report, ensure_ascii=False))
    return 0 if ok else 1


# ---------- main ----------

def _build_parser():
    p = argparse.ArgumentParser(
        prog="method.py",
        description="方法与实验章节写作的确定性辅助脚本（scan/verify/export/selftest）。")
    p.add_argument("--skill-dir", default=None, help="Skill 根目录（默认 $SKILL_DIR 或脚本上级目录）")
    sub = p.add_subparsers(dest="cmd")

    sp = sub.add_parser("scan", help="扫描材料目录，抽取参数/命令/数据集/缺失项")
    sp.add_argument("--case", default=None, help="case.json 路径（提取 case_id + output_contract）")
    sp.add_argument("--input", dest="input_dir", default=None, help="材料目录")
    sp.add_argument("--work", default=None, help="工作目录（默认 $WORK_DIR 或 /app/work）")
    sp.add_argument("material_dir", nargs="?", default=None, help="材料目录（位置参数兼容）")

    vp = sub.add_parser("verify", help="校验 method.json 结构/一致性/合同覆盖")
    vp.add_argument("--input", dest="input_path", default=None, help="method.json 路径")
    vp.add_argument("--work", default=None, help="工作目录（读 work/contract.json）")
    vp.add_argument("path", nargs="?", default=None, help="method.json 路径（位置参数兼容）")

    ep = sub.add_parser("export", help="渲染 method.json 为 output 产物")
    ep.add_argument("--input", dest="input_path", default=None, help="method.json 路径")
    ep.add_argument("--work", default=None, help="工作目录（读 work/contract.json）")
    ep.add_argument("--output", default=None, help="输出目录（默认 $OUT_DIR 或 /app/output）")
    ep.add_argument("path", nargs="?", default=None, help="method.json 路径（位置参数兼容）")

    sub.add_parser("selftest", help="内置自测")
    return p


def main(argv):
    parser = _build_parser()
    args = parser.parse_args(argv)
    cmd = args.cmd or "selftest"

    def _work(work_arg):
        return work_arg or os.environ.get("WORK_DIR", "/app/work")

    def _out(out_arg):
        return out_arg or os.environ.get("OUT_DIR", "/app/output")

    if cmd == "scan":
        work = _work(args.work)
        material_dir = args.input_dir or args.material_dir or os.path.join(work, "material")
        doc = _scan(material_dir)
        if args.case:
            case = _read_json(args.case, {})
            doc["case_id"] = case.get("case_id", "")
            contract = case.get("output_contract")
            doc["output_contract"] = contract if isinstance(contract, dict) else {}
            os.makedirs(work, exist_ok=True)
            _write_text(os.path.join(work, "case_id.txt"), str(doc.get("case_id", "")))
            _write_json(os.path.join(work, "contract.json"), contract if isinstance(contract, dict) else {})
        os.makedirs(work, exist_ok=True)
        _write_json(os.path.join(work, "extracted.json"), doc)
        print(json.dumps({"ok": True, "files": len(doc["files"]),
                          "params": len(doc["params"]), "commands": len(doc["commands"]),
                          "datasets": len(doc["datasets"]), "gap_candidates": len(doc.get("gap_candidates", []))},
                         ensure_ascii=False))
        return 0

    if cmd == "verify":
        work = _work(args.work)
        path = args.input_path or args.path or os.path.join(work, "method.json")
        doc = _read_json(path, {})
        contract = _read_json(os.path.join(work, "contract.json"), None)
        r = _verify(doc, contract)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["fail_count"] == 0 else 1

    if cmd == "export":
        work = _work(args.work)
        out = _out(args.output)
        path = args.input_path or args.path or os.path.join(work, "method.json")
        doc = _read_json(path, {})
        contract = _read_json(os.path.join(work, "contract.json"), None)
        r = _export(doc, out, contract)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r.get("ok") else 1

    # selftest
    return _selftest()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
