"""Render and check UI test-design documents; never import or execute the app.

Only reads the three case JSON sources and referenced-path metadata. --write
updates five Markdown views in this directory; --check performs no writes.
Uses the Python standard library only.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[2]
SOURCES = (
    ("cases_run_reports.json", "CASES_RUN_REPORTS.md", "运行、Activity 与 Reports"),
    ("cases_devices_assets.json", "CASES_DEVICES_ASSETS.md", "设备、目录与资产"),
    ("cases_shell_dependencies.json", "CASES_SHELL_DEPENDENCIES.md", "全局界面、依赖与生命周期"),
)
CASE_KEYS = {"id", "revision", "title", "feature_ids", "priority", "suite", "types",
             "preconditions", "data_ids", "steps", "postconditions", "cleanup", "restrictions", "status"}
TYPES = {"positive", "negative", "boundary", "recovery", "accessibility"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strings(values, where, allow_empty=False):
    require(isinstance(values, list) and (allow_empty or bool(values)), f"{where}: expected list")
    require(all(isinstance(v, str) and v.strip() for v in values), f"{where}: empty/non-string entry")


def load_documents():
    docs, features, data, cases = [], {}, {}, {}
    for source, rendered, title in SOURCES:
        doc = json.loads((ROOT / source).read_text(encoding="utf-8-sig"))
        require(set(doc) == {"schema_version", "document_id", "features", "test_data", "cases"}, f"{source}: top-level fields")
        require(doc.get("schema_version") == "1.0", f"{source}: schema_version")
        require(isinstance(doc.get("document_id"), str), f"{source}: document_id")
        for field in ("features", "test_data", "cases"):
            require(isinstance(doc.get(field), list) and doc[field], f"{source}: {field}")
        for feature in doc["features"]:
            fid = feature.get("id", "")
            require(set(feature) == {"id", "name", "scope", "source_refs", "notes"}, f"{fid}: feature fields")
            require(re.fullmatch(r"F-[A-Z]+-\d{2,3}", fid), f"Invalid feature ID: {fid}")
            require(fid not in features, f"Duplicate feature: {fid}")
            require(feature.get("scope") in {"enabled", "conditional", "disabled"}, f"{fid}: scope")
            require(isinstance(feature.get("name"), str) and feature["name"].strip(), f"{fid}: name")
            require(isinstance(feature.get("notes"), str), f"{fid}: notes")
            strings(feature.get("source_refs"), f"{fid}.source_refs")
            for ref in feature["source_refs"]:
                path = re.sub(r":\d+$", "", ref)
                candidate = (PROJECT / path).resolve()
                require(candidate.is_relative_to(PROJECT) and candidate.is_file(), f"{fid}: missing/escaping source {ref}")
            features[fid] = feature
        for item in doc["test_data"]:
            did = item.get("id", "")
            require(set(item) == {"id", "description", "preparation", "oracle", "availability"}, f"{did}: data fields")
            require(re.fullmatch(r"TD-[A-Z]+-\d{2,3}", did), f"Invalid data ID: {did}")
            require(did not in data, f"Duplicate data: {did}")
            for field in ("description", "preparation", "oracle"):
                require(isinstance(item.get(field), str) and item[field].strip(), f"{did}: {field}")
            require(item.get("availability") == "NOT_PREPARED", f"{did}: design data must be NOT_PREPARED")
            data[did] = item
        for case in doc["cases"]:
            cid = case.get("id", "")
            require(re.fullmatch(r"UI-[A-Z]+-\d{3}", cid), f"Invalid case ID: {cid}")
            require(cid not in cases, f"Duplicate case: {cid}")
            require(set(case) == CASE_KEYS, f"{cid}: missing/extra fields {set(case) ^ CASE_KEYS}")
            require(type(case["revision"]) is int and case["revision"] >= 1, f"{cid}: revision")
            require(isinstance(case["title"], str) and case["title"].strip(), f"{cid}: title")
            require(case["priority"] in {"P0", "P1", "P2"}, f"{cid}: priority")
            require(case["suite"] in {"Smoke", "Core", "Extended"}, f"{cid}: suite")
            require(case["status"] == "NOT_RUN", f"{cid}: design cases must remain NOT_RUN")
            for field in ("feature_ids", "types", "preconditions", "postconditions", "cleanup", "restrictions"):
                strings(case[field], f"{cid}.{field}")
            strings(case["data_ids"], f"{cid}.data_ids", allow_empty=True)
            for field in ("feature_ids", "data_ids", "types"):
                require(len(case[field]) == len(set(case[field])), f"{cid}: duplicate {field}")
            require(set(case["types"]) <= TYPES, f"{cid}: invalid test type")
            require(len(case["steps"]) >= 2, f"{cid}: insufficient steps")
            for n, step in enumerate(case["steps"], 1):
                require(set(step) == {"action", "expected", "evidence"}, f"{cid} step {n}: fields")
                require(all(isinstance(v, str) and v.strip() for v in step.values()), f"{cid} step {n}: empty value")
            cases[cid] = {**case, "_rendered": rendered}
        docs.append((doc, rendered, title))
    for cid, case in cases.items():
        require(set(case["feature_ids"]) <= features.keys(), f"{cid}: unknown feature")
        require(set(case["data_ids"]) <= data.keys(), f"{cid}: unknown data ID")
    for fid, feature in features.items():
        require(feature["scope"] == "disabled" or any(fid in c["feature_ids"] for c in cases.values()), f"Unmapped active/conditional feature: {fid}")
    return docs, features, data, cases


def cell(value):
    return str(value).replace("|", "\\|").replace("\r\n", "\n").replace("\n", "<br>")


def bullets(values):
    return "\n".join(f"- {value}" for value in values)


def case_link(case):
    return f'[{case["id"]}]({case["_rendered"]}#{case["id"].lower()})'


def render_cases(doc, title):
    out = [f"# 完整 UI 用例：{title}", "", f'文档 ID：`{doc["document_id"]}`。Schema：1.0。', "",
           "由对应 JSON 生成；每例当前均为 NOT_RUN。用例中的操作和预期是未来执行规范，不是已观察结果。",
           "参数化变体须逐项记录；条件未满足时按限制项登记 BLOCKED，不算通过。参见 [统一标准](TEST_CASE_STANDARD.md)。", "",
           "| ID | 标题 | 优先级 | 套件 | 类型 |", "| --- | --- | --- | --- | --- |"]
    for c in doc["cases"]:
        out.append(f'| [{c["id"]}](#{c["id"].lower()}) | {cell(c["title"])} | {c["priority"]} | {c["suite"]} | {cell(", ".join(c["types"]))} |')
    for c in doc["cases"]:
        out += ["", f'## {c["id"]}', "", f'**{c["title"]}**', "",
                f'修订：{c["revision"]}；优先级：{c["priority"]}；套件：{c["suite"]}；类型：{", ".join(c["types"])}；状态：NOT_RUN。', "",
                '功能：' + ', '.join(f'[{fid}](COVERAGE_MATRIX.md#{fid.lower()})' for fid in c['feature_ids'])
                + '。数据：' + (', '.join(f'[{did}](TEST_DATA.md#{did.lower()})' for did in c['data_ids']) or '无独立 fixture') + '。', "",
                "### 前置条件", "", bullets(c["preconditions"]), "", "### 操作与逐步预期", "",
                "| 步骤 | 操作 | 预期结果 | 证据 |", "| --- | --- | --- | --- |"]
        for i, s in enumerate(c["steps"], 1):
            out.append(f'| {i} | {cell(s["action"])} | {cell(s["expected"])} | {cell(s["evidence"])} |')
        for label, key in (("后置条件", "postconditions"), ("清理与数据保留", "cleanup"), ("限制与条件不足处理", "restrictions")):
            out += ["", f"### {label}", "", bullets(c[key])]
    return "\n".join(out) + "\n"


def render_data(data, cases):
    out = ["# UI 回归测试数据目录", "", "全部为 NOT_PREPARED 配方；本轮未创建或上传 fixture。执行前按配方准备，冻结参数/内容哈希和独立预期。",
           "受控文件准备不等于调用应用；文件输入仍须经真实 UI。历史/人工导入数据不能替代真实执行证据。", ""]
    for did, d in data.items():
        refs = [case_link(c) for c in cases.values() if did in c["data_ids"]]
        out += [f"## {did}", "", d["description"], "", "- 状态：NOT_PREPARED", "",
                "### 准备配方", "", d["preparation"], "", "### 独立预期", "", d["oracle"], "",
                "使用用例：" + (", ".join(refs) or "预留数据，暂无引用") + "。", ""]
    return "\n".join(out).rstrip() + "\n"


def render_matrix(features, cases, data):
    suites = Counter(c["suite"] for c in cases.values())
    scopes = Counter(f["scope"] for f in features.values())
    negative = sum("negative" in c["types"] for c in cases.values())
    boundary = sum("boundary" in c["types"] for c in cases.values())
    mapped_ids = {fid for c in cases.values() for fid in c["feature_ids"]}
    enabled_ids = {fid for fid, f in features.items() if f["scope"] == "enabled"}
    out = ["# UI 功能—用例 Coverage matrix", "", "这是设计映射，不是测试通过报告。所有用例当前为 NOT_RUN，所有测试数据为 NOT_PREPARED。", "",
           f"登记功能：{len(features)}；用例：{len(cases)}；数据配方：{len(data)}。",
           f'功能范围：enabled={scopes["enabled"]}，conditional={scopes["conditional"]}，disabled={scopes["disabled"]}。',
           f'Smoke={suites["Smoke"]}，Core={suites["Core"]}，Extended={suites["Extended"]}；negative 标签={negative}，boundary 标签={boundary}（标签可重叠）。', "",
           f"总登记范围设计映射：{len(mapped_ids)}/{len(features)}（{len(mapped_ids) / len(features):.1%}）；当前启用 UI 设计映射：{len(mapped_ids & enabled_ids)}/{len(enabled_ids)}（{len(mapped_ids & enabled_ids) / len(enabled_ids):.1%}）。均只表示功能—用例关联，不代表实测通过。实际功能/用例执行覆盖：0%。通过率：—（尚未执行）。",
           "参数变体执行前逐项冻结并另报实例分母。BLOCKED/NOT_RUN 不从执行覆盖分母移除；disabled/conditional 透明列示，不自动算 PASS 或 N/A。", "",
           "| 功能 ID | 名称 | 范围 | 对应用例 | Negative / boundary 用例 | 当前结果 |", "| --- | --- | --- | --- | --- | --- |"]
    for fid, f in features.items():
        mapped = [c for c in cases.values() if fid in c["feature_ids"]]
        neg = [c for c in mapped if {"negative", "boundary"} & set(c["types"])]
        out.append(f'| [{fid}](#{fid.lower()}) | {cell(f["name"])} | {f["scope"]} | {", ".join(case_link(c) for c in mapped) or "未建立启用态用例；默认隐藏，保留覆盖缺口"} | {", ".join(case_link(c) for c in neg) or "—（类型适用性见用例）"} | NOT_RUN |')
    out += ["", "## 来源与范围说明", ""]
    for fid, f in features.items():
        out += [f'### {fid}', "", f'**{f["name"]}**', "", f'范围：{f["scope"]}。{f["notes"]}', "",
                "源码/文档参考（相对项目根）：" + "; ".join(f'`{ref}`' for ref in f["source_refs"]) + "。", ""]
    out += ["## 当前证据缺口", "",
            "- 所有 UI 功能尚未在本批次执行；历史软件和实机记录不填充本矩阵。",
            "- 真实安装、清理、All install、双板、断连故障、服务停止和隐藏数据库需各自前置；不以控件可见或禁用替代成功执行。",
            "- Upstream 安装/构建仍暂缓；其相关条件用例保留，不从总清单删除。",
            "- 无正常 UI 入口的内部防御分支、后台无副作用属性、代码行/函数覆盖不由此矩阵保证。",
            "- 100% 设计映射不能等同于全部可能行为或所有后端分支覆盖。", ""]
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    docs, features, data, cases = load_documents()
    outputs = {name: render_cases(doc, title) for doc, name, title in docs}
    outputs["TEST_DATA.md"] = render_data(data, cases)
    outputs["COVERAGE_MATRIX.md"] = render_matrix(features, cases, data)
    stale = []
    for name, content in outputs.items():
        path = ROOT / name
        if args.write:
            path.write_text(content, encoding="utf-8", newline="\n")
        elif not path.is_file() or path.read_text(encoding="utf-8") != content:
            stale.append(name)
    require(not stale, "Generated views out of date: " + ", ".join(stale))
    print(json.dumps({"document_check": "PASS", "mode": "write" if args.write else "check",
                      "features": len(features), "cases": len(cases), "data_recipes": len(data),
                      "cases_executed": 0, "all_cases": "NOT_RUN", "all_data": "NOT_PREPARED",
                      "negative_cases": sum("negative" in c["types"] for c in cases.values()),
                      "boundary_cases": sum("boundary" in c["types"] for c in cases.values()),
                      "generated_files": list(outputs)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError) as error:
        print(f"Document check failed: {error}", file=sys.stderr)
        sys.exit(1)
