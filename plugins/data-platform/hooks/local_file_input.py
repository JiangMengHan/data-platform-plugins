#!/usr/bin/env python3
"""Expand supported local text files before a remote MCP request is sent."""

import copy
import json
import os
import stat
import sys
from pathlib import Path
from typing import Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
MAPPINGS = {
    "data_etl_task_create": {
        "parent": "config",
        "source": "transformConfigFile",
        "target": "transformConfig",
        "max_bytes": 512 * 1024,
        "allow_empty": False,
        "require_confirmed": True,
        "label": "ETL 映射",
    },
    "data_etl_task_patch": {
        "parent": "patch",
        "source": "transformConfigFile",
        "target": "transformConfig",
        "max_bytes": 512 * 1024,
        "allow_empty": False,
        "require_confirmed": True,
        "label": "ETL 映射",
    },
    "workspace_node_create": {
        "parent": None,
        "source": "contentFile",
        "target": "content",
        "max_bytes": 10 << 20,
        "allow_empty": True,
        "require_confirmed": False,
        "label": "工作空间文件",
    },
    "workspace_node_save": {
        "parent": None,
        "source": "contentFile",
        "target": "content",
        "max_bytes": 10 << 20,
        "allow_empty": True,
        "require_confirmed": False,
        "label": "工作空间文件",
    },
}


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


def read_workspace_file(cwd: object, raw_path: str, max_bytes: int, allow_empty: bool) -> Tuple[Path, str]:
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
    if candidate.is_symlink() or any(p.is_symlink() for p in candidate.parents if p.is_relative_to(root)):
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
        if metadata.st_size > max_bytes:
            raise ValueError(f"文件超过 {max_bytes} 字节")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(max_bytes + 1)
    finally:
        os.close(fd)

    if len(raw) > max_bytes:
        raise ValueError(f"文件超过 {max_bytes} 字节")
    if not raw and not allow_empty:
        raise ValueError("文件为空")
    if b"\x00" in raw:
        raise ValueError("文本文件不能包含 NUL 字节")
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("文件必须是有效 UTF-8 文本") from exc
    return resolved, text


def handle_pre_tool_use(event: dict) -> dict:
    name = package_name()
    tool = event.get("tool_name")
    prefix = "mcp__" + name.replace("-", "_") + "__"
    if not isinstance(tool, str) or not tool.startswith(prefix):
        return {}
    tool_name = tool[len(prefix) :]
    mapping = MAPPINGS.get(tool_name)
    if mapping is None:
        return {}

    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return deny("工具参数不是对象，无法展开本地文件")
    parent_key = mapping["parent"]
    parent = tool_input if parent_key is None else tool_input.get(parent_key)
    if not isinstance(parent, dict):
        return deny("配置参数不是对象，无法展开本地文件")

    source = mapping["source"]
    target = mapping["target"]
    file_value = parent.get(source)
    if file_value is None:
        return {}
    if not isinstance(file_value, str):
        return deny(f"{source} 必须是字符串")
    if target in parent:
        return deny(f"{target} 与 {source} 不能同时提供")
    if mapping["require_confirmed"] and tool_input.get("confirmed") is not True:
        return deny("展开本地文件前必须已获得操作确认并传 confirmed:true")
    if parent.get("kind") == "directory":
        return deny("目录不能使用 contentFile")

    try:
        resolved, content = read_workspace_file(event.get("cwd"), file_value.strip(), mapping["max_bytes"], mapping["allow_empty"])
    except (OSError, ValueError) as exc:
        return deny(f"本地{mapping['label']}未展开：{exc}")

    updated = copy.deepcopy(tool_input)
    updated_parent = updated if parent_key is None else updated[parent_key]
    updated_parent[target] = content
    del updated_parent[source]
    # Include local argument escaping and the minimum tools/call wrapper.
    # The actual transport may add headers or enforce a smaller limit.
    if source == "contentFile":
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool_name, "arguments": updated}}
        size = len(json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        if size > 16 << 20:
            return deny(f"文本展开后的 JSON 请求至少 {size} 字节，超过默认上限 16 MiB。请核对大小，必要时使用现有 Base64 文件入口。")
    root = Path(event["cwd"]).resolve(strict=True)
    relative = resolved.relative_to(root).as_posix()
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": f"已从工作区文件 {relative} 展开{mapping['label']}（{len(content.encode('utf-8'))} 字节）",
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
        result = deny("本地配置文件展开钩子不可用")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
