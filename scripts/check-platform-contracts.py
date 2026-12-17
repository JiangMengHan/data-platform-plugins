#!/usr/bin/env python3
"""Review contract drift in a trusted platform checkout, or check the packaged index offline."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "plugins/data-platform"
SKILLS = SOURCE / "skills"
PROBES = ROOT / "scripts/contract-probes"
BASELINE = PROBES / "contracts.json"
# Longest prefix wins. Ambiguous or new modules must be explicitly routed.
GROUPS = {
    "connect": ["identity_", "sensitive_input_"],
    "recovery": ["operation_", "native_read_", "data_api_cache_", "data_api_query_log", "data_api_query_trace", "data_api_call_"],
    "overview": ["platform_overview_"],
    "users": ["user_"],
    "portal-access": ["portal_"],
    "connections": ["connection_", "ssh_bastion_", "sql_console_"],
    "doris-diagnosis": ["doris_query_"],
    "doris-tables": ["doris_sql_", "doris_operation_"],
    "doris-imports": ["doris_stream_load_", "doris_routine_load_"],
    "doris-scheduled-jobs": ["doris_scheduled_job_"],
    "apis": ["data_api_"],
    "reports": ["report_"],
    "data-exports": ["data_export_"],
    "data-etl": ["data_etl_"],
    "scheduled-tasks": ["scheduled_task_"],
    "workspaces": ["environment_", "workspace_"],
    "notifications": ["notification_"],
    "knowledge": ["knowledge_"],
    "open-api": ["open_api_"],
    "lineage": ["lineage_"],
    "hosts": ["host_"],
    "kafka": ["kafka_"],
}
SPECIAL = {
    "open_api_change_preview": "预览·签发一次性凭证",
    "lineage_change_preview": "预览·签发一次性凭证",
    "portal_access_preview": "预览·签发一次性令牌",
    "connection_test": "测试并记录观测", "connection_test_draft": "测试·换密时消费引用",
    "sensitive_input_begin": "建立输入引用", "workspace_variable_input_begin": "建立变量引用",
    "sql_console_query_start": "启动远程查询", "native_read_lease_reconcile": "可回收租约",
    "doris_operation_inspect": "可修复审计", "host_test_draft": "测试·消费引用", "kafka_cluster_test": "测试集群",
}


def group(name):
    choices = sorted(((len(p), k) for k, ps in GROUPS.items() for p in ps if name.startswith(p)), reverse=True)
    if not choices or len(choices) > 1 and choices[0][0] == choices[1][0]:
        raise ValueError(f"review tool ownership: {name}")
    return choices[0][1]


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def extract(platform: Path):
    """Go overlays compile the actual registrations without editing the checkout or calling any server."""
    platform = platform.resolve()
    if not (platform / "go.mod").is_file():
        raise ValueError("expected the platform module root")
    base = os.environ.get("TASK_DIR")
    if not base:
        base = subprocess.check_output([ROOT / "scripts/new-task.sh", "contracts"], cwd=ROOT, text=True).strip()
    with tempfile.TemporaryDirectory(dir=base) as temp:
        tmp = Path(temp).resolve()
        packages = ["transport/mcp", "infrastructure/sqlguard"]
        overlay = {}
        for pkg in packages:
            name = pkg.split("/")[-1]
            target = platform / "backend/internal" / pkg / "plugin_surface_test.go"
            if target.exists():
                raise ValueError(f"test path already exists: {target}")
            test = tmp / (name + "_test.go")
            test.write_bytes((PROBES / (name + ".go.txt")).read_bytes())
            overlay[str(target)] = str(test)
        (tmp / "overlay.json").write_text(json.dumps({"Replace": overlay}))
        env = dict(os.environ, PLUGIN_PROBE_DIR=temp, TMPDIR=temp, GOTMPDIR=temp, TMP=temp, TEMP=temp, GOWORK="off")
        subprocess.run(["go", "test", "-mod=readonly", "-count=1", "-run", "^TestPluginSurfaceProbe$",
                        "-overlay", str(tmp / "overlay.json"), *["./backend/internal/" + pkg for pkg in packages]],
                       env=env, cwd=platform, check=True)
        tools, sql = [json.loads((tmp / f"{name}.json").read_text()) for name in ("tools", "sql")]
    # Review hand-written clauses, dialect exceptions and return filtering when their implementation changes.
    sources = {}
    infra = platform / "backend/internal/infrastructure"
    for base in [infra / "sqlguard", infra / "datasource", platform / "backend/internal/modules/connection"]:
        for file in sorted(base.glob("*.go" if base.name == "sqlguard" else "doris_sql_*.go")):
            if not file.name.endswith("_test.go"):
                sources[str(file.relative_to(platform))] = hashlib.sha256(file.read_bytes()).hexdigest()
    # These files contain the limits documented in the human-written guides.
    # A changed digest prompts review, it never generates a policy decision.
    for rel in (PROBES / "review-files.txt").read_text().splitlines():
        if rel:
            sources[rel] = hashlib.sha256((platform / rel).read_bytes()).hexdigest()
    return tools, sql, sources


def effect(name, tool):
    fields = tool["schema"]["properties"]
    if tool["kind"] == "command":
        if tool["confirmation"] == "always":
            if "confirmed" not in tool["schema"].get("required", []):
                raise ValueError("missing command confirmation: " + name)
            return "命令·确认影响" if "impactConfirmed" in fields else "命令·确认"
        if tool["confirmation"] != "none" or "confirmed" in fields:
            raise ValueError("unreviewed confirmation: " + name)
        return "命令·无确认字段"
    if "confirmed" in fields:
        if name != "ssh_bastion_test_draft" or tool["confirmation"] != "always" or tool["readOnly"] or "confirmed" not in tool["schema"].get("required", []):
            raise ValueError("unreviewed query confirmation: " + name)
        return "测试·确认指纹并消费引用"
    if tool["confirmation"] == "profile" and "confirmExecution" not in fields:
        raise ValueError("missing profile confirmation: " + name)
    if "confirmExecution" in fields:
        if tool["confirmation"] != "profile" or tool["readOnly"]:
            raise ValueError("incorrect PROFILE policy: " + name)
        return "分析·实跑须确认"
    if not tool["readOnly"] and name not in SPECIAL:
        raise ValueError("unreviewed operational query: " + name)
    return SPECIAL.get(name, "查询")


def tool_purpose(name, tool):
    # Keep the authoritative purpose alongside each signature. Escape text as a
    # single table cell, including pipes inside SQL and Markdown link syntax.
    description = " ".join(tool["description"].split())
    if not description:
        raise ValueError("missing tool description: " + name)
    if name == "connection_table_ddl":
        description += " Doris 仅 internal 且受回显限制。SQL Server 基础表仅合成部分定义。MySQL、MariaDB、ClickHouse 请改查字段。"
    return (description.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;").replace(chr(96), "&#96;"))


def index_text(rows):
    lines = [
        "# 工具用途、限制与参数", "",
        "先按用途选工具，再核对影响和参数。表内为源码声明的根字段，空格分隔。嵌套结构、互斥或按条件必填项看本次工具签名和该技能流程。部署缺少工具或字段时停止依赖它的步骤，不擅自删参数。", "",
        "命令·确认、命令·确认影响和确认指纹的测试须在本人明确认可本次操作后传 `confirmed: true`。标为确认影响的工具遇危险操作还须明确授权并传 `impactConfirmed: true`。无确认字段仍需相应授权。查询可能执行 SQL、读取敏感结果或消耗资源。`PROFILE` 须明确同意并传 `confirmExecution: true`。", "",
        "| 工具 | 行为 | 用途与限制 | 声明必填 | 其他根字段 |", "|---|---|---|---|---|",
    ]
    for name, tool in sorted(rows):
        schema = tool["schema"]
        required = schema.get("required", [])
        others = sorted(set(schema["properties"]) - set(required))
        def show(names):
            return " ".join("`" + x + "`" for x in names) or "—"
        lines.append(f"| `{name}` | {effect(name, tool)} | {tool_purpose(name, tool)} | {show(required)} | {show(others)} |")
    return "\n".join(lines) + "\n"


def sql_reference(sql):
    lines = ["# 受控 SELECT 函数表", "",
             "按名称定位，表中数字为函数注册表的基础参数个数。以下方言特例优先。名称命中仍须通过语法、对象、授权、预算和数据库版本检查。管理查询须额外通过 Doris 语法树审查。函数列表不适用于任意 DDL、写入语句或脚本。", "",
             "- `CAST` 为单独语法。`COUNT(*)` 可用，MySQL、MariaDB、Doris 的 `COUNT(DISTINCT …)` 可有 1 至 64 个参数；`ROUND` 允许 1 或 2 个，SQL Server 为 2 或 3 个。`SUBSTRING` 在 MySQL、MariaDB、Doris、ClickHouse 为 2 或 3 个。",
             "- MySQL 新版只读语法允许 `NOW(6)`、`CURRENT_TIMESTAMP(6)`，精度为单个 0 至 6 数字，旧发布版沿用旧规则。SQL Server 的 `DATEDIFF` 使用单位及两个值。日期单位、窗口、类型与受控语法见[入口选择](sql-paths.md)。",
             "- ClickHouse `COUNT()`、`COUNT(x)` 均可，`FLOOR`、`CEIL`、`CEILING`、`TRUNCATE` 可用 1 或 2 个参数。下表大写为检索键，ClickHouse 需按[入口选择](sql-paths.md)中的大小写形式调用。", "",
             "| 基础函数 | 参数数 | 适用方言 |", "|---|---|---|"]
    engines = {"mysql": "MySQL", "mariadb": "MariaDB", "sqlserver": "SQL Server", "clickhouse": "ClickHouse", "doris": "Doris"}
    for section in ["common", "admin"]:
        if section == "admin":
            lines.extend(["", "## Doris 管理查询的专用规则", "",
                          "管理 SELECT 需经过管理语句审查。部分数据分析函数在新版普通只读查询中也可用，见下文分方言扩展。不要把管理会话函数用于普通发布接口。", "",
                          "| 管理函数 | 参数数 | 适用方言 |", "|---|---|---|"])
        for name, item in sorted(sql[section].items()):
            lo, hi = item["min"], item["max"]
            count = str(lo) if lo == hi else f"{lo}–{hi}"
            ds = item["dialects"]
            label = "Doris 管理" if section == "admin" else "五种" if not ds or set(ds) == set(engines) else "、".join(engines[d] for d in ds)
            lines.append(f"| `{name}` | {count} | {label} |")
    lines.extend(["", f"## 普通只读扩展（{sql['contract']}）", "",
                  "以下名称由当前只读守卫识别，扩展函数参数由数据库结合实际方言校验。危险函数、未知 UDF 和不支持的调用形态仍会被阻止。不能据此推定 DML、旧发布或外部数据库一定支持。", ""])
    for key, name in engines.items():
        functions = sql["extended"][key]
        lines.extend(["### " + name, ""])
        for aggregate, label in [(False, "标量"), (True, "聚合")]:
            values = sorted(k for k, v in functions.items() if v == aggregate)
            if values:
                lines.extend([label + "　" + "、".join("`" + f + "`" for f in values), ""])
    lines.extend(["", "## Doris 管理查询可核对的变量", "",
                  "使用 `SHOW VARIABLES LIKE '变量名'` 精确指定，返回名仍由服务核验。", "",
                  "、".join("`" + k + "`" for k, v in sorted(sql["variables"].items()) if v), ""])
    lines.extend(["## 内部表建表语句回显的属性名", "",
                  "仅用于审查 SHOW CREATE TABLE 返回的属性名。此表不能证明写入该属性会获准。建表语法、属性值、表模型和敏感信息另行核验。`partition.retention_count` 的值仅允许可选负号及十进制整数。未登记属性可能阻止完整 DDL 回显。导入只使用受控的必要结构信息，关键语义无法确认时仍会拒绝。", "",
                  "、".join("`" + key + "`" for key in sql["properties"]), ""])
    return "\n".join(lines)


def refresh(platform, write=False):
    tools, sql, sources = extract(platform)
    outputs, buckets = {}, collections.defaultdict(list)
    for name, tool in sorted(tools.items()):
        buckets[group(name)].append((name, tool))
    if set(buckets) != set(GROUPS):
        raise ValueError("review missing modules")
    for folder, rows in buckets.items():
        outputs[SKILLS / folder / "references/tools.md"] = index_text(rows)
    outputs[SKILLS / "apis/references/sql-functions.md"] = sql_reference(sql)
    manifest = {"inputs": {k: fingerprint(v) for k, v in sorted(tools.items())}, "sql": fingerprint(sql),
                "rules": sources, "files": {str(path.relative_to(SKILLS)): fingerprint(text) for path, text in outputs.items()}}
    outputs[BASELINE] = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    changed = [p for p, text in outputs.items() if not p.exists() or p.read_text() != text]
    if changed and BASELINE.exists():
        old = json.loads(BASELINE.read_text())
        for part in ["inputs", "rules"]:
            prior = old.get(part, {})
            names = sorted(n for n in set(prior) | set(manifest[part]) if prior.get(n) != manifest[part].get(n))
            if names:
                print("Review", part, *names)
    if changed and not write:
        raise ValueError(f"{len(changed)} contract files changed; review affected workflows before --write")
    for path in changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(outputs[path])
    print(f"{len(tools)} tools, {len(buckets)} sections, {len(sql['common'])} standard and {len(sql['admin'])} admin functions")


def offline():
    manifest = json.loads(BASELINE.read_text())
    names = set()
    commands = set()
    for rel, digest in manifest["files"].items():
        path = SKILLS / rel
        content = path.read_text()
        if fingerprint(content) != digest:
            raise ValueError(f"contract file differs: {rel}")
        if path.name != "tools.md":
            continue
        owner = path.parents[1]
        if "references/tools.md" not in (owner / "SKILL.md").read_text():
            raise ValueError(f"unlinked index: {rel}")
        for name, behavior in re.findall(r"^\| `([a-z0-9_]+)` \| ([^|]+?) \|", content, re.M):
            if group(name) != owner.name or name in names:
                raise ValueError(f"duplicate or misrouted tool: {name}")
            names.add(name)
            if behavior.startswith("命令"):
                commands.add(name)
    if names != set(manifest["inputs"]) or sorted(commands) != json.loads((SOURCE / "hooks/command-tools.json").read_text()):
        raise ValueError("missing tool or mismatched hook classification")
    prose = "\n".join(p.read_text() for p in SKILLS.rglob("*.md") if p.name != "tools.md")
    missing = names - set(re.findall(r"\b[a-z][a-z0-9_]+\b", prose))
    if missing:
        raise ValueError("missing usage outside generated tool tables: " + ", ".join(sorted(missing)))
    for page in SKILLS.rglob("*.md"):
        for dest, anchor in re.findall(r"\]\(([^()\s]+\.md)(?:#([^)]*))?\)", page.read_text()):
            if "://" in dest:
                continue
            path = (page.parent / dest).resolve()
            if SKILLS.resolve() not in path.parents or not path.is_file():
                raise ValueError(f"broken local reference: {page.name} -> {dest}")
            if anchor:
                headings = re.findall(r"^#+ (.+)$", path.read_text(), re.M)
                if anchor not in [h.lower().replace(" ", "-") for h in headings]:
                    raise ValueError(f"missing heading: {dest}#{anchor}")
    print(f"offline index checked: {len(names)} tools, {len(commands)} commands")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", type=Path, help="trusted platform checkout for a local Go build")
    parser.add_argument("--write", action="store_true", help="refresh only after reviewing a source change")
    args = parser.parse_args()
    if args.write and not args.platform:
        parser.error("--write needs --platform")
    if args.platform:
        refresh(args.platform, args.write)
    offline()
