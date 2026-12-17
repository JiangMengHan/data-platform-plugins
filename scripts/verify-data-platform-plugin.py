#!/usr/bin/env python3
"""Validate the private plugin and optionally compare an installed copy."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import build_hooks


def files(root: Path) -> set[Path]:
    result = {Path(".codex-plugin/plugin.json"), Path(".mcp.json")}
    if (root / "GENERATED.md").is_file():
        result.add(Path("GENERATED.md"))
    for folder in ("assets", "skills", "hooks"):
        result.update(path.relative_to(root) for path in (root / folder).rglob("*")
                      if path.is_file() and "__pycache__" not in path.parts)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", choices=("data-platform", "dev-data-platform", "prod-data-platform"), default="data-platform", help="source package to inspect")
    parser.add_argument("--installed", type=Path, help="installed plugin version directory to compare")
    args = parser.parse_args()
    project = Path(__file__).resolve().parent.parent
    subprocess.run([sys.executable, str(project / "scripts/check-platform-contracts.py")], check=True)
    subprocess.run([sys.executable, str(project / "scripts/sync-data-platform-plugins.py"), "--check"], check=True)
    source = project / "plugins" / args.plugin
    manifest = json.loads((source / ".codex-plugin" / "plugin.json").read_text())
    if manifest.get("name") != args.plugin or not manifest.get("version") or manifest.get("skills") != "./skills/" or manifest.get("mcpServers") != "./.mcp.json" or manifest.get("hooks") != "./hooks/hooks.json":
        raise ValueError("invalid plugin manifest")
    if not all((source / "hooks" / name).is_file() for name in ("hooks.json", "launch.sh", "GO-LICENSE.txt", "command-tools.json")):
        raise ValueError("missing plugin hook resources")
    for field in ("composerIcon", "logo"):
        icon = manifest.get("interface", {}).get(field, "")
        if not icon.startswith("./assets/") or not (source / icon).is_file():
            raise ValueError(f"missing plugin {field} asset")
    servers = json.loads((source / ".mcp.json").read_text()).get("mcpServers", {})
    if set(servers) != {args.plugin}:
        raise ValueError("plugin MCP server name does not match its package")
    for skill in (source / "skills").iterdir():
        if skill.is_dir() and not (skill / "SKILL.md").is_file():
            raise ValueError(f"missing skill entry: {skill.name}")
    if args.installed:
        installed = args.installed.expanduser().resolve()
        if not (installed / "skills").is_dir():
            raise ValueError("installed plugin directory is missing")
        source_files, installed_files = files(source), files(installed)
        differences = sorted(str(path) for path in source_files ^ installed_files)
        differences.extend(str(path) for path in sorted(source_files & installed_files) if (source / path).read_bytes() != (installed / path).read_bytes())
        differences.extend(str(path) for path in sorted(source_files & installed_files)
                           if path.parent == Path("hooks/bin") and build_hooks.needs_execute(installed / path))
        if differences:
            print("plugin package differs from source:", file=sys.stderr)
            for path in differences:
                print(f"  {path}", file=sys.stderr)
            return 1
        print(f"installed {args.plugin} {manifest['version']} matches source")
    else:
        print(f"{args.plugin} {manifest['version']} package structure is valid")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        print(f"plugin verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
