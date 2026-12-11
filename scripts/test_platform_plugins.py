#!/usr/bin/env python3
"""Verify environment isolation and generated plugin drift detection."""
import contextlib
import importlib.util
import io
import json
import os
import posixpath
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

script = Path(__file__).with_name("sync-data-platform-plugins.py")
spec = importlib.util.spec_from_file_location("sync_platform_plugins", script)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class PluginEnvironmentTest(unittest.TestCase):
    def test_packages_have_disjoint_names_and_correct_servers(self):
        names = set()
        for plugin, (_, url) in sync.ENVIRONMENTS.items():
            generated = sync.generated_files(plugin)
            servers = json.loads(generated[".mcp.json"])["mcpServers"]
            self.assertEqual(servers, {plugin: {"url": url}})
            manifest = json.loads(generated[".codex-plugin/plugin.json"])
            self.assertEqual(manifest["interface"]["composerIcon"], "./assets/icon.png")
            self.assertEqual(manifest["interface"]["logo"], "./assets/icon.png")
            icon_name = "dev-icon.png" if plugin.startswith("dev-") else "prod-icon.png"
            self.assertEqual(generated["assets/icon.png"], (sync.SOURCE / "assets" / icon_name).read_bytes())
            self.assertTrue(generated["assets/icon.png"].startswith(b"\x89PNG\r\n\x1a\n"))
            for path, content in generated.items():
                if not path.endswith("/SKILL.md"):
                    continue
                text = content.decode()
                match = re.search(r"^name:\s*(\S+)\s*$", text, re.MULTILINE)
                self.assertIsNotNone(match, path)
                self.assertTrue(match.group(1).startswith(plugin + "-"), path)
                self.assertNotIn(match.group(1), names)
                names.add(match.group(1))
                self.assertIn("只使用 `dev-data-platform`" if plugin.startswith("dev-") else "明确要求连接线上", text)
            connect = generated["skills/connect/SKILL.md"].decode()
            self.assertIn("codex mcp login " + plugin, connect)
            troubleshoot = generated["skills/connect/references/troubleshooting.md"].decode()
            self.assertIn(url, troubleshoot)
            if plugin.startswith("prod-"):
                self.assertNotIn("http://192.168.105.56/api/mcp", troubleshoot)

    def test_skill_references_are_packaged_for_each_environment(self):
        link_pattern = re.compile(r"(?<!!)\[[^\]]+\]\(([^)\s]+)")
        for plugin in sync.ENVIRONMENTS:
            generated = sync.generated_files(plugin)
            for path, content in generated.items():
                if not path.startswith("skills/") or not path.endswith(".md"):
                    continue
                for link in link_pattern.findall(content.decode()):
                    target = link.split("#", 1)[0].split("?", 1)[0]
                    if not target or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                        continue
                    with self.subTest(plugin=plugin, path=path, link=link):
                        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
                        self.assertTrue(resolved.startswith("skills/"), resolved)
                        self.assertIn(resolved, generated)

    def test_each_skill_routes_multi_operation_tasks_to_planning(self):
        for plugin in sync.ENVIRONMENTS:
            generated = sync.generated_files(plugin)
            workflow = "skills/task-planning/SKILL.md"
            self.assertIn(workflow, generated)
            for path, content in generated.items():
                if path.endswith("/SKILL.md") and path != workflow:
                    with self.subTest(plugin=plugin, path=path):
                        self.assertIn("](../task-planning/SKILL.md)", content.decode())

    def test_legacy_report_access_example_separates_system_permissions(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("""
                CREATE TABLE fixed_query (id INTEGER PRIMARY KEY, name TEXT, relation INTEGER, creator TEXT);
                CREATE TABLE sys_role (id INTEGER PRIMARY KEY);
                CREATE TABLE sys_user_role (user_id INTEGER, role_id INTEGER);
                CREATE TABLE sys_role_fixed_query (role_id INTEGER, permission_id INTEGER);
                CREATE TABLE sys_role_permission (role_id INTEGER, permission_id INTEGER);
                INSERT INTO fixed_query VALUES (13, 'role report', 13, 'other@example.invalid');
                INSERT INTO fixed_query VALUES (14, 'creator report', 13, 'owner@example.invalid');
                INSERT INTO fixed_query VALUES (15, 'system permission only', 13, 'other@example.invalid');
                INSERT INTO fixed_query VALUES (16, 'second role report', 13, 'other@example.invalid');
                INSERT INTO fixed_query VALUES (17, 'orphan role report', 13, 'other@example.invalid');
                INSERT INTO sys_role VALUES (1), (2);
                INSERT INTO sys_user_role VALUES (7, 1), (7, 2), (7, 3);
                INSERT INTO sys_role_fixed_query VALUES (1, 13), (2, 13), (2, 16), (3, 17);
                INSERT INTO sys_role_permission VALUES (1, 15);
            """)
            for plugin in sync.ENVIRONMENTS:
                doc = sync.generated_files(plugin)["skills/legacy-migration/references/permissions-and-folders.md"].decode()
                example = re.search(r"```sql\n(.*?)\n```", doc, re.DOTALL)
                self.assertIsNotNone(example, plugin)
                rows = db.execute(example.group(1), ("owner@example.invalid", 7)).fetchall()
                self.assertEqual({row[0] for row in rows}, {13, 14, 16, 17}, plugin)
                self.assertEqual(len(rows), 4, plugin)
                self.assertEqual(db.execute(example.group(1), ("owner@example.invalid", 99)).fetchall()[0][0], 14)

    def test_drift_and_unmanaged_targets_are_not_overwritten(self):
        previous_root = sync.ROOT
        work = Path(os.environ.get("TMPDIR", "."))
        with tempfile.TemporaryDirectory(prefix="plugin-check-", dir=work) as name:
            try:
                sync.ROOT = Path(name)
                expected = sync.generated_files("dev-data-platform")
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    self.assertTrue(sync.synchronize("dev-data-platform", expected, False))
                    self.assertTrue(sync.synchronize("dev-data-platform", expected, True))
                    target = sync.ROOT / "plugins/dev-data-platform"
                    skill = target / "skills/connect/SKILL.md"
                    skill.write_text(skill.read_text() + "drift\n")
                    self.assertFalse(sync.synchronize("dev-data-platform", expected, True))
                    (target / sync.MARKER).unlink()
                    with self.assertRaises(ValueError):
                        sync.synchronize("dev-data-platform", expected, False)
                    self.assertTrue(skill.read_text().endswith("drift\n"))
            finally:
                sync.ROOT = previous_root


class KnowledgeReviewHookTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="knowledge-hooks-", dir=os.environ["TMPDIR"])
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / "plugin-data"

    def invoke(self, plugin, event, *, data=True):
        root = sync.ROOT / "plugins" / plugin
        env = dict(os.environ, PLUGIN_ROOT=str(root), PYTHONDONTWRITEBYTECODE="1")
        if data:
            env["PLUGIN_DATA"] = str(self.data)
        else:
            env.pop("PLUGIN_DATA", None)
        result = subprocess.run(
            [sys.executable, str(root / "hooks/knowledge_review.py")],
            input=json.dumps(event, ensure_ascii=False), text=True, capture_output=True, env=env, check=True,
        )
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    @staticmethod
    def event(plugin, tool, *, session="session-a", turn="turn-a", kind="PostToolUse"):
        return {
            "hook_event_name": kind, "session_id": session, "turn_id": turn,
            "tool_name": "mcp__" + plugin.replace("-", "_") + "__" + tool,
            "tool_input": {"private": "SECRET_NOT_FOR_STORAGE"},
            "tool_response": {"result": "PRIVATE_RESULT_NOT_FOR_STORAGE"},
        }

    @staticmethod
    def stop(*, session="session-a", turn="turn-a", active=False):
        return {"hook_event_name": "Stop", "session_id": session, "turn_id": turn, "stop_hook_active": active}

    def test_matchers_only_include_declared_commands_and_own_environment(self):
        for plugin in sync.ENVIRONMENTS:
            root = sync.ROOT / "plugins" / plugin
            commands = json.loads((root / "hooks/command-tools.json").read_text())
            config = json.loads((root / "hooks/hooks.json").read_text())
            prefix = "mcp__" + plugin.replace("-", "_") + "__"
            for event in ("PreToolUse", "PostToolUse"):
                matcher = config["hooks"][event][0]["matcher"]
                for command in commands:
                    self.assertRegex(prefix + command, matcher)
                for query in ("identity_me", "knowledge_search", "connection_tables", "sql_console_query_start", "data_api_query_checked", "workspace_runs", "unknown_future_tool"):
                    self.assertIsNone(re.match(matcher, prefix + query), (plugin, event, query))
                other = "prod-data-platform" if plugin.startswith("dev-") else "dev-data-platform"
                self.assertIsNone(re.match(matcher, "mcp__" + other.replace("-", "_") + "__data_api_create"))
                self.assertRegex(prefix + "sql_console_execute", matcher)

    def test_query_and_unknown_tools_do_not_schedule_a_review(self):
        plugin = "dev-data-platform"
        for tool in ("identity_me", "knowledge_search", "data_api_query", "unknown_future_tool"):
            self.assertEqual(self.invoke(plugin, self.event(plugin, tool)), {})
        self.assertEqual(self.invoke(plugin, self.stop()), {})
        self.assertFalse(self.data.exists())

    def test_command_reviews_once_per_turn_without_storing_payload(self):
        plugin = "dev-data-platform"
        self.assertEqual(self.invoke(plugin, self.event(plugin, "data_api_create", kind="PreToolUse")), {})
        self.assertEqual(self.invoke(plugin, self.event(plugin, "data_api_create")), {})
        self.assertEqual(self.invoke(plugin, self.event(plugin, "data_api_publish")), {})
        state = self.data / "knowledge-review"
        self.assertEqual(len(list(state.glob("*.pending"))), 1)
        for path in state.iterdir():
            self.assertEqual(path.read_bytes(), b"")
            self.assertNotIn("SECRET", path.name)
        result = self.invoke(plugin, self.stop())
        self.assertEqual(result.get("decision"), "block")
        self.assertIn("dev-data-platform-business-knowledge", result["reason"])
        self.assertNotIn("SECRET_NOT_FOR_STORAGE", result["reason"])
        self.assertNotIn("PRIVATE_RESULT_NOT_FOR_STORAGE", result["reason"])
        self.assertEqual(self.invoke(plugin, self.event(plugin, "knowledge_create")), {})
        self.assertEqual(self.invoke(plugin, self.stop(active=True)), {})
        self.assertEqual(self.invoke(plugin, self.stop(active=True)), {})
        self.assertEqual(len(list(state.glob("*.reviewed"))), 1)
        self.assertEqual(len(list(state.glob("*.pending"))), 0)
        self.assertEqual(self.invoke(plugin, self.event(plugin, "data_api_create", turn="turn-b")), {})
        self.assertEqual(self.invoke(plugin, self.stop(turn="turn-b"))["decision"], "block")

    def test_failed_command_is_reviewed_without_a_post_tool_event(self):
        plugin = "dev-data-platform"
        self.assertEqual(self.invoke(plugin, self.event(plugin, "data_api_create", kind="PreToolUse")), {})
        result = self.invoke(plugin, self.stop())
        self.assertEqual(result.get("decision"), "block")
        self.assertEqual(self.invoke(plugin, self.stop(active=True)), {})
        self.assertEqual(self.invoke(plugin, self.event(plugin, "connection_list", turn="query-turn", kind="PreToolUse")), {})
        self.assertEqual(self.invoke(plugin, self.stop(turn="query-turn")), {})

    def test_other_hook_continuation_does_not_skip_first_review(self):
        plugin = "dev-data-platform"
        self.invoke(plugin, self.event(plugin, "workspace_run_start"))
        self.assertEqual(self.invoke(plugin, self.stop(active=True))["decision"], "block")
        self.assertEqual(self.invoke(plugin, self.stop(active=True)), {})

    def test_environments_and_sessions_do_not_share_markers(self):
        dev, prod = "dev-data-platform", "prod-data-platform"
        self.invoke(dev, self.event(dev, "data_api_create"))
        self.assertEqual(self.invoke(prod, self.stop()), {})
        self.assertEqual(self.invoke(dev, self.stop(session="other-session")), {})
        self.assertEqual(self.invoke(dev, self.event(prod, "data_api_create")), {})
        self.assertEqual(self.invoke(dev, self.stop())["decision"], "block")
        self.invoke(prod, self.event(prod, "data_api_create"))
        result = self.invoke(prod, self.stop())
        self.assertEqual(result["decision"], "block")
        self.assertIn("prod-data-platform-business-knowledge", result["reason"])
        self.assertIn("未明确要求线上时不连接线上", result["reason"])

    def test_invalid_context_warns_without_exposing_input(self):
        plugin = "dev-data-platform"
        result = self.invoke(plugin, self.event(plugin, "data_api_create"), data=False)
        self.assertIn("不可用", result["systemMessage"])
        self.assertNotIn("SECRET_NOT_FOR_STORAGE", json.dumps(result, ensure_ascii=False))
        self.assertEqual(self.invoke(plugin, self.stop(), data=False), {})

    def test_stale_markers_are_removed_without_touching_other_files(self):
        plugin = "dev-data-platform"
        state = self.data / "knowledge-review"
        state.mkdir(parents=True)
        expired = state / ("a" * 64 + ".pending")
        expired.touch()
        old = time.time() - 25 * 60 * 60
        os.utime(expired, (old, old))
        other = state / "unrelated.txt"
        other.write_text("keep")
        self.invoke(plugin, self.event(plugin, "data_api_create"))
        self.assertFalse(expired.exists())
        self.assertEqual(other.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
