#!/usr/bin/env python3
"""Refresh the plugin hook's command classification from a platform checkout."""

import argparse
import json
import re
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "plugins/data-platform/hooks/command-tools.json"
ENTRY = re.compile(r'^\s*\{Name:\s*"([a-z0-9_]+)",\s*Kind:\s*(Query|Command)\s*,', re.MULTILINE)
NAMED_ENTRY = re.compile(r'^\s*\{Name:', re.MULTILINE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True, help="platform backend/internal/transport/mcp/registry.go")
    parser.add_argument("--write", action="store_true", help="update the shared command list; otherwise only compare")
    args = parser.parse_args()
    source = args.registry.read_text(encoding="utf-8")
    entries = ENTRY.findall(source)
    if not entries or len(entries) != len(NAMED_ENTRY.findall(source)):
        raise ValueError("could not classify every named MCP registry entry")
    names = [name for name, _ in entries]
    if len(names) != len(set(names)):
        raise ValueError("duplicate MCP tool name in registry")
    expected = json.dumps(sorted(name for name, kind in entries if kind == "Command"), indent=2) + "\n"
    if args.write:
        TARGET.write_text(expected, encoding="utf-8")
        print(f"wrote {len(json.loads(expected))} command tool names")
    elif not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != expected:
        print("plugin command tool names differ from the platform registry", file=sys.stderr)
        return 1
    else:
        print(f"verified {len(json.loads(expected))} command tool names")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError) as exc:
        print(f"MCP command classification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
