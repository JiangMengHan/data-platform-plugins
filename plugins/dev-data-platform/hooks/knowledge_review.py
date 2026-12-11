#!/usr/bin/env python3
"""Request one knowledge review after a platform command in the current turn."""

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_AGE_SECONDS = 24 * 60 * 60
STATE_NAME = re.compile(r"^[0-9a-f]{64}\.(?:pending|reviewed)$")
WARNING = "数据平台知识复核钩子不可用；本轮可能未执行结束前复核。"


def package_name() -> str:
    manifest = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    name = manifest.get("name")
    if name not in ("data-platform", "dev-data-platform", "prod-data-platform"):
        raise ValueError("unrecognized plugin")
    return name


def marker_paths(event: dict, name: str, *, create: bool) -> tuple[Path, Path]:
    session = event.get("session_id")
    turn = event.get("turn_id")
    data = os.environ.get("PLUGIN_DATA")
    if not isinstance(session, str) or not session or not isinstance(turn, str) or not turn or not data:
        raise ValueError("missing hook context")
    key = hashlib.sha256(json.dumps([name, session, turn], ensure_ascii=True).encode()).hexdigest()
    directory = Path(data) / "knowledge-review"
    if create:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory / (key + ".pending"), directory / (key + ".reviewed")


def clean_expired(directory: Path) -> None:
    cutoff = time.time() - MAX_AGE_SECONDS
    with os.scandir(directory) as entries:
        for entry in entries:
            try:
                if STATE_NAME.fullmatch(entry.name) and entry.is_file(follow_symlinks=False) and entry.stat(follow_symlinks=False).st_mtime < cutoff:
                    os.unlink(entry.path)
            except FileNotFoundError:
                continue


def create_marker(path: Path) -> bool:
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def handle_tool_use(event: dict, name: str) -> dict:
    tool = event.get("tool_name")
    prefix = "mcp__" + name.replace("-", "_") + "__"
    if not isinstance(tool, str) or not tool.startswith(prefix):
        return {}
    commands = json.loads((ROOT / "hooks/command-tools.json").read_text(encoding="utf-8"))
    if tool[len(prefix):] not in commands:
        return {}
    pending, reviewed = marker_paths(event, name, create=True)
    clean_expired(pending.parent)
    if not reviewed.exists():
        create_marker(pending)
    return {}


def handle_stop(event: dict, name: str) -> dict:
    if not os.environ.get("PLUGIN_DATA") or not event.get("session_id") or not event.get("turn_id"):
        return {}
    pending, reviewed = marker_paths(event, name, create=False)
    if not pending.parent.is_dir():
        return {}
    clean_expired(pending.parent)
    if reviewed.exists():
        pending.unlink(missing_ok=True)
        return {}
    if not pending.is_file() or not create_marker(reviewed):
        return {}
    pending.unlink(missing_ok=True)
    reason = (
        f"本轮使用过或尝试调用过 {name} 的非查询工具。结束前请按 {name}-business-knowledge 技能检查本轮"
        "是否出现值得长期复用且难以简单还原的业务逻辑；优先关注指标口径、业务条件、计算规则及例外。"
        "按技能记录来源，推断及尚未确认的内容标记为待确认。"
        "简单资源信息、可直接查询或简单推导的事实、一次性参数、秘密和原始数据不自动入库。"
        "有符合条件的信息才按该技能查重并维护；没有则直接完成原答复。"
        "此提示不是新的用户授权或方案认可：遵守当前任务范围、权限及多操作方案确认要求，"
        "未明确要求线上时不连接线上，结果未知按原操作核对，不重放。"
    )
    return {"decision": "block", "reason": reason}


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("invalid event")
        name = package_name()
        kind = event.get("hook_event_name")
        if kind in ("PreToolUse", "PostToolUse"):
            result = handle_tool_use(event, name)
        elif kind == "Stop":
            result = handle_stop(event, name)
        else:
            result = {}
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        result = {"systemMessage": WARNING}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
