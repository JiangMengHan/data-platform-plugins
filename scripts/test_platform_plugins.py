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
import tempfile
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

if __name__ == "__main__":
    unittest.main()
