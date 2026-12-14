#!/usr/bin/env python3
"""Expand an ETL Bloblang file before the remote MCP request is sent."""

import copy
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 512 * 1024


def package_name() -> str:
    manifest = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    name = manifest.get("name")
    if name not in ("data-platform", "dev-data-platform", "prod-data-platform"):
        raise ValueError("unrecognized plugin")
    return name


def deny(reason: str) -> dict:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def read_workspace_file(cwd: object, raw_path: str) -> Tuple[Path, str]:
    if not isinstance(cwd, str) or not cwd:
        raise ValueError("缺少当前工作区")
    if not raw_path or "\x00" in raw_path or "\n" in raw_path or "\r" in raw_path:
        raise ValueError("文件路径为空或包含无效字符")

    root = Path(cwd).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("当前工作区不是目录")
    candidate = Path(raw_path)
    if candidate.is_absolute():
        raise ValueError("只接受当前工作区内的相对路径")
    candidate = root / candidate
    if candidate.is_symlink():
        raise ValueError("不允许引用符号链接")
    if not candidate.exists():
        raise ValueError("文件不存在")

    resolved = candidate.resolve(strict=True)
    if resolved == root or not resolved.is_relative_to(root):
        raise ValueError("文件必须位于当前工作区")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(candidate, flags)
    except OSError as exc:
        raise ValueError("无法安全打开文件") from exc
    try:
        metadata = os.fstat(fd)
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError("只允许普通文件")
        if metadata.st_size > MAX_BYTES:
            raise ValueError("文件超过 524288 字节")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(MAX_BYTES + 1)
    finally:
        os.close(fd)

    if len(raw) > MAX_BYTES:
        raise ValueError("文件超过 524288 字节")
    if not raw:
        raise ValueError("文件为空")
    if b"\x00" in raw:
        raise ValueError("映射文件不能包含 NUL 字节")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("文件必须是有效 UTF-8 文本") from exc
    return resolved, text


def handle_pre_tool_use(event: dict) -> dict:
    name = package_name()
    tool = event.get("tool_name")
    match = re.fullmatch(
        r"mcp__" + re.escape(name.replace("-", "_")) + r"__(data_etl_task_(?:create|patch))",
        tool if isinstance(tool, str) else "",
    )
    if match is None:
        return {}

    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return deny("ETL 工具参数不是对象，无法展开本地文件")
    parent_key = "config" if match.group(1) == "data_etl_task_create" else "patch"
    parent = tool_input.get(parent_key)
    if not isinstance(parent, dict):
        return deny("ETL 配置参数不是对象，无法展开本地文件")

    file_value = parent.get("transformConfigFile")
    if file_value is None:
        return {}
    if not isinstance(file_value, str):
        return deny("transformConfigFile 必须是字符串")
    if "transformConfig" in parent:
        return deny("transformConfig 与 transformConfigFile 不能同时提供")
    if tool_input.get("confirmed") is not True:
        return deny("展开本地文件前必须已获得操作确认并传 confirmed:true")

    try:
        resolved, content = read_workspace_file(event.get("cwd"), file_value.strip())
    except (OSError, ValueError) as exc:
        return deny(f"本地 ETL 配置未展开：{exc}")

    updated = copy.deepcopy(tool_input)
    updated[parent_key]["transformConfig"] = content
    del updated[parent_key]["transformConfigFile"]
    root = Path(event["cwd"]).resolve(strict=True)
    relative = resolved.relative_to(root).as_posix()
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": f"已从工作区文件 {relative} 展开 Bloblang 映射（{len(content.encode('utf-8'))} 字节）",
            "updatedInput": updated,
        }
    }


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("invalid event")
        result = handle_pre_tool_use(event) if event.get("hook_event_name") == "PreToolUse" else {}
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        result = deny("本地 ETL 配置文件展开钩子不可用")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
