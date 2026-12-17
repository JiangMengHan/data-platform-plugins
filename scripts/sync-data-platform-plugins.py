#!/usr/bin/env python3
"""Synchronize the independently distributed environment plugins."""
from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import build_hooks

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "plugins/data-platform"
ENVIRONMENTS = {
    "dev-data-platform": ("测试服", "http://192.168.105.56/api/mcp"),
    "prod-data-platform": ("线上", "https://d5j5mt3a8work.iccgame.com/api/mcp"),
}
MARKER = "GENERATED.md"


def hook_config(name: str) -> bytes:
    hooks_dir = SOURCE / "hooks"
    commands = json.loads((hooks_dir / "command-tools.json").read_text())
    if not isinstance(commands, list) or not commands or any(not isinstance(item, str) or not re.fullmatch(r"[a-z0-9_]+", item) for item in commands) or commands != sorted(set(commands)):
        raise ValueError("invalid or unsorted knowledge hook command list")
    lineage = json.loads((hooks_dir / "lineage-tools.json").read_text())
    if (not isinstance(lineage, list) or not lineage
            or any(not isinstance(tool, str) or tool not in commands or tool.startswith("lineage_") for tool in lineage)
            or lineage != sorted(set(lineage))):
        raise ValueError("expected sorted, unique lineage review triggers from non-lineage commands")
    config = json.loads((hooks_dir / "hooks.json").read_text())
    matcher = "^mcp__" + name.replace("-", "_") + "__(?:" + "|".join(commands) + ")$"
    for event in ("PreToolUse", "PostToolUse"):
        groups = config.get("hooks", {}).get(event, [])
        knowledge = [
            group
            for group in groups
            if any(handler.get("command", "").endswith(" knowledge-review") for handler in group.get("hooks", []))
        ]
        if len(knowledge) != 1:
            raise ValueError(f"expected one knowledge {event} hook group")
        knowledge[0]["matcher"] = matcher
        if event == "PreToolUse":
            local_files = [
                group
                for group in groups
                if any(handler.get("command", "").endswith(" local-file") for handler in group.get("hooks", []))
            ]
            if len(local_files) != 1:
                raise ValueError("expected one local file PreToolUse hook group")
            local_files[0]["matcher"] = "^mcp__" + name.replace("-", "_") + "__(?:data_etl_task_create|data_etl_task_patch|workspace_node_create|workspace_node_save)$"
    return (json.dumps(config, ensure_ascii=False, indent=2) + "\n").encode()


def generated_files(name: str) -> dict[str, bytes]:
    label, url = ENVIRONMENTS[name]
    base = json.loads((SOURCE / ".codex-plugin/plugin.json").read_text())
    manifest = copy.deepcopy(base)
    manifest["name"] = name
    manifest["description"] = f"{label}专用插件。" + base["description"]
    manifest["interface"]["displayName"] = f"数据开发平台（{label}）"
    manifest["interface"]["shortDescription"] = f"{label} · " + base["interface"]["shortDescription"]
    manifest["interface"]["composerIcon"] = "./assets/icon.png"
    manifest["interface"]["logo"] = "./assets/icon.png"
    manifest["interface"]["brandColor"] = "#087F72" if name.startswith("dev-") else "#1119B8"
    server = {"mcpServers": {name: {"url": url}}}
    output = {
        ".codex-plugin/plugin.json": (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode(),
        ".mcp.json": (json.dumps(server, ensure_ascii=False, indent=2) + "\n").encode(),
        "assets/icon.png": (SOURCE / "assets" / ("dev-icon.png" if name.startswith("dev-") else "prod-icon.png")).read_bytes(),
        MARKER: "由 scripts/sync-data-platform-plugins.py 从 plugins/data-platform 生成；修改共享技能后重新生成，不单独修改此目录。\n".encode(),
    }
    hooks = SOURCE / "hooks"
    for path in sorted(p for p in hooks.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        relative = "hooks/" + path.relative_to(hooks).as_posix()
        output[relative] = hook_config(name) if relative == "hooks/hooks.json" else path.read_bytes()
    skills = SOURCE / "skills"
    paths = sorted(p for p in skills.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    names = []
    for path in paths:
        if path.name == "SKILL.md":
            match = re.search(r"^name:\s*(data-platform-[a-z0-9-]+)\s*$", path.read_text(), re.MULTILINE)
            if not match:
                raise ValueError(f"invalid shared skill name: {path}")
            names.append(match.group(1))
    if len(names) != len(set(names)):
        raise ValueError("duplicate shared skill names")
    name_map = {item: name.replace("-data-platform", "") + "-" + item for item in names}
    pattern = re.compile(r"(?<![a-zA-Z0-9_-])(" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?![a-zA-Z0-9_-])")
    for path in paths:
        relative = path.relative_to(skills).as_posix()
        text = path.read_text()
        text = pattern.sub(lambda m: name_map[m.group(1)], text)
        text = text.replace("mcp__data_platform", "mcp__" + name.replace("-", "_"))
        if relative == "connect/SKILL.md":
            text = text.replace("连接data-platform", "连接" + name)
            text = text.replace("codex mcp login浏览器授权", "codex mcp login " + name + " 浏览器授权")
        if relative == "connect/references/troubleshooting.md" and name.startswith("prod-"):
            text = text.replace("http://192.168.105.56/api/mcp", url).replace("开发服务器", "线上服务器")
        if path.name == "SKILL.md":
            text = re.sub(r"^description:\s*", "description: " + label + "：", text, count=1, flags=re.MULTILINE)
            first, separator, rest = text.partition("\n---\n")
            if not separator:
                raise ValueError(f"invalid skill frontmatter: {path}")
            if name.startswith("dev-"):
                banner = "**当前环境：测试服。** 只使用 `dev-data-platform` 对应的 MCP 工具，不混用线上插件。日常任务未指定环境时默认测试服。删除、覆盖等操作的环境不明确时先澄清，不能默认执行。"
            else:
                banner = "**当前环境：线上。** 只有用户对当前任务明确要求连接线上时才使用 `prod-data-platform` 对应的 MCP 工具，不混用测试服。环境不明确时先询问。只读授权不含写入。线上删除须先说明目标、影响和恢复限制，取得明确确认。"
            text = first + separator + "\n" + banner + "\n\n" + rest.lstrip("\n")
        output["skills/" + relative] = text.encode()
    return output


def synchronize(name: str, expected: dict[str, bytes], check: bool) -> bool:
    target = ROOT / "plugins" / name
    if target.is_symlink() or target.exists() and not (target / MARKER).is_file():
        raise ValueError(f"refusing to overwrite an unmanaged plugin: {name}")
    existing = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file() and "__pycache__" not in p.parts} if target.exists() else set()
    unexpected = sorted(existing - set(expected))
    if unexpected:
        raise ValueError(f"unexpected files in generated plugin {name}: {', '.join(unexpected)}")
    changed = []
    for relative, content in expected.items():
        dest = target / relative
        if any(parent.is_symlink() for parent in (dest, *dest.parents) if parent != ROOT.parent):
            raise ValueError(f"symlinks are not supported: {dest}")
        executable = relative.startswith("hooks/bin/") and not relative.endswith(".exe")
        if not dest.is_file() or dest.read_bytes() != content or (executable and build_hooks.needs_execute(dest)):
            changed.append(relative)
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(content)
                if executable:
                    dest.chmod(0o755)
    if check and changed:
        print(f"{name} is out of date: {', '.join(changed)}", file=sys.stderr)
        return False
    print(f"{name}: {'verified' if check else 'generated'} ({len(expected)} files)")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify generated environment plugins without writing")
    args = parser.parse_args()
    source_hook = SOURCE / "hooks/hooks.json"
    expected_source_hook = hook_config("data-platform")
    if source_hook.read_bytes() != expected_source_hook:
        if args.check:
            print("shared plugin hook matcher is out of date", file=sys.stderr)
            return 1
        source_hook.write_bytes(expected_source_hook)
    build_hooks.build(args.check)
    packages = {name: generated_files(name) for name in ENVIRONMENTS}
    results = [synchronize(name, files, args.check) for name, files in packages.items()]
    return 0 if all(results) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"plugin synchronization failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
