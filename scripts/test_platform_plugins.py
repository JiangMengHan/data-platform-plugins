#!/usr/bin/env python3
"""Verify environment isolation and generated plugin drift detection."""
import contextlib
import importlib.util
import io
import json
import os
import posixpath
import re
import runpy
import shutil
import sqlite3
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

script = Path(__file__).with_name("sync-data-platform-plugins.py")
spec = importlib.util.spec_from_file_location("sync_platform_plugins", script)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


contract_spec = importlib.util.spec_from_file_location("platform_contracts", script.with_name("check-platform-contracts.py"))
contracts = importlib.util.module_from_spec(contract_spec)
contract_spec.loader.exec_module(contracts)


RETIRED_RESOLUTION_TOOLS = {
    "scheduled_task_api_acknowledge", "scheduled_task_import_acknowledge",
    "scheduled_task_workspace_acknowledge", "scheduled_task_run_reconcile",
    "workspace_pending", "workspace_run_acknowledge", "workspace_reconcile",
    "data_etl_run_reconcile", "native_read_lease_reconcile",
    "doris_stream_load_inspect", "doris_operation_inspect",
}


class ContractTests(unittest.TestCase):
    def test_prefix_routing_and_unknown_module(self):
        self.assertEqual(contracts.group("data_api_cache_clear"), "recovery")
        self.assertEqual(contracts.group("data_api_query_checked"), "apis")
        self.assertEqual(contracts.group("portal_access_get"), "portal-access")
        self.assertEqual(contracts.group("resident_task_status"), "resident-tasks")
        self.assertEqual(contracts.group("resident_run_log"), "resident-tasks")
        with self.assertRaises(ValueError):
            contracts.group("future_module_write")

    def test_tool_purpose_stays_with_its_signature(self):
        row = {"kind": "query", "readOnly": True, "confirmation": "none",
               "schema": {"properties": {"id": {}, "page": {}}, "required": ["id"]},
               "description": "查询版本 | 当前值\n[说明](a.md) <历史>"}
        table = contracts.index_text([("data_api_get", row)])
        entry, = [line for line in table.splitlines() if line.startswith("| `data_api_get`")]
        name, effect, purpose, required, optional = [s.strip() for s in entry.strip("|").split("|")]
        self.assertEqual((name, effect, required, optional), ("`data_api_get`", "查询", "`id`", "`page`"))
        self.assertIn("查询版本", purpose)
        self.assertNotIn("[说明](", purpose)
        self.assertNotIn("<历史>", purpose)
        with self.assertRaisesRegex(ValueError, "missing tool description"):
            contracts.index_text([("data_api_get", dict(row, description=" "))])

    def test_execution_effect_is_not_inferred_from_kind_alone(self):
        row = {"kind": "query", "readOnly": False, "confirmation": "profile",
               "schema": {"properties": {"confirmExecution": {}}}}
        self.assertIn("实跑", contracts.effect("data_api_saved_sql_analysis", row))
        row["readOnly"] = True
        with self.assertRaises(ValueError):
            contracts.effect("data_api_saved_sql_analysis", row)
        row.update(readOnly=False, confirmation="always")
        row["schema"] = {"properties": {"confirmed": {}}, "required": ["confirmed"]}
        self.assertIn("指纹", contracts.effect("ssh_bastion_test_draft", row))
        with self.assertRaises(ValueError):
            contracts.effect("future_test", row)
        row["schema"] = {"properties": {}}
        row["readOnly"] = False
        with self.assertRaises(ValueError):
            contracts.effect("future_query", row)
        row.update(kind="command", confirmation="none")
        self.assertIn("无确认字段", contracts.effect("knowledge_patch", row))
        row["confirmation"] = "always"
        with self.assertRaises(ValueError):
            contracts.effect("future_write", row)

    def test_offline_requires_fingerprints_links_guidance_and_hook_agreement(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            folder = source / "skills/apis"
            table = folder / "references/tools.md"
            table.parent.mkdir(parents=True)
            (source / "hooks").mkdir()
            note = folder / "SKILL.md"
            content = "| `data_api_publish` | 命令·确认 | `id` | — |\n"
            link = "[table](references/tools.md)"
            baseline = source / "contracts.json"
            baseline.write_text(json.dumps({"inputs": {"data_api_publish": "hash"},
                                           "files": {"apis/references/tools.md": contracts.fingerprint(content)}}))
            old = contracts.SOURCE, contracts.SKILLS, contracts.BASELINE
            self.addCleanup(self.restore_paths, old)
            contracts.SOURCE, contracts.SKILLS, contracts.BASELINE = source, source / "skills", baseline
            table.write_text(content)
            hook = source / "hooks/command-tools.json"
            hook.write_text('["data_api_publish"]')
            good = "data_api_publish " + link
            note.write_text(good)
            with contextlib.redirect_stdout(io.StringIO()):
                contracts.offline()
            for text, reason in [("data_api_publish", "unlinked"), (link, "missing usage"),
                                 (good + " [x](absent.md)", "broken local"),
                                 (good + " [x](SKILL.md#removed)", "missing heading")]:
                note.write_text(text)
                with self.assertRaisesRegex(ValueError, reason):
                    contracts.offline()
            note.write_text(good)
            hook.write_text("[]")
            with self.assertRaisesRegex(ValueError, "mismatched hook"):
                contracts.offline()
            table.write_text(content + "changed")
            with self.assertRaisesRegex(ValueError, "contract file differs"):
                contracts.offline()

    @staticmethod
    def restore_paths(values):
        contracts.SOURCE, contracts.SKILLS, contracts.BASELINE = values

    def test_migration_decision_paths(self):
        for name in ("data-platform", "dev-data-platform", "prod-data-platform"):
            skills = contracts.ROOT / "plugins" / name / "skills"
            for rel, phrases in {
                "scheduled-tasks/SKILL.md": ["sourceDatabase?", "observedMicrosColumn?", "31 项"],
                "apis/references/sql-paths.md": ["GROUP_CONCAT", "PROFILE", "QUALIFY"],
                "apis/references/sql-functions.md": ["JSON_EXTRACT", "partition.retention_count"],
                "doris-tables/references/allowlist.md": ["MODIFY COMMENT", "MODIFY COLUMN", "effect=not_applied"],
                "recovery/references/commands.md": ["operation_log_get({id:operationId})", "doris_operation_get({operationId})"],
                "notifications/SKILL.md": ["audienceToken", "previewToken"],
                "portal-access/SKILL.md": ["super_admin", "groupsTruncated", "portal_preview_conflict",
                                           "copyFromUserId", "changed=false", "operation_attempt_get"],
            }.items():
                with self.subTest(package=name, guide=rel):
                    guide = (skills / rel).read_text()
                    for phrase in phrases:
                        self.assertIn(phrase, guide)


class PluginEnvironmentTest(unittest.TestCase):
    def test_resident_controls_and_receipts_are_independent_of_etl(self):
        active = {"taskId", "expectedRevision", "expectedRunId"}
        target = {"taskId", "expectedRevision"}
        writes = {
            "resident_task_create": {"config"},
            "resident_task_update_checked": target | {"config"},
            "resident_task_start_checked": target,
            "resident_task_restart_checked": active,
            "resident_task_stop_checked": active,
            "resident_task_switch_checked": active | {"targetRevision"},
            "resident_task_delete_checked": target,
        }
        reads = {"resident_task_list", "resident_task_get", "resident_task_status", "resident_task_versions",
                 "resident_run_list", "resident_run_get", "resident_run_log", "resident_task_request_get"}
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)
                commands = set(json.loads(package["hooks/command-tools.json"]))
                lineage = set(json.loads(package["hooks/lineage-tools.json"]))
                self.assertEqual({n for n in commands if n.startswith("resident_")}, set(writes))
                self.assertEqual(lineage & set(writes),
                                 set(writes) - {"resident_task_restart_checked", "resident_task_stop_checked"})
                self.assertTrue({"data_etl_task_create", "data_etl_task_patch"} <= commands & lineage)
                guide = package["skills/resident-tasks/SKILL.md"].decode()
                index = package["skills/resident-tasks/references/tools.md"].decode()
                rows = {}
                for line in index.splitlines():
                    if line.startswith("| `"):
                        name, effect, _, required, optional = (cell.strip() for cell in line.strip("|").split("|"))
                        rows[name.strip("`")] = effect, set(re.findall(r"`(\w+)`", required)), optional
                self.assertEqual(set(rows), reads | set(writes))
                for name, (effect, required, _) in rows.items():
                    self.assertIn(f"`{name}`", guide)
                    if name in writes:
                        self.assertEqual(effect, "命令·确认")
                        self.assertEqual(required, {"confirmed", "requestId"} | writes[name])
                    else:
                        self.assertEqual(effect, "查询")
                self.assertIn("`targetRevision`", rows["resident_task_start_checked"][2])
                self.assertIn("`includePartitions`", rows["resident_task_status"][2])
                self.assertEqual(rows["resident_task_request_get"][1], {"requestId", "action"})
                self.assertIn("`taskId`", rows["resident_task_request_get"][2])
                self.assertIn("parentId", package["skills/workspaces/SKILL.md"].decode())
                notifications = package["skills/notifications/SKILL.md"].decode()
                self.assertIn("sourceType=RESIDENT_TASK", notifications)
                for event in ("FAILED", "EXIT_UNKNOWN", "RESTART_EXHAUSTED", "STALLED", "LAG_GROWTH"):
                    self.assertIn(f"`RESIDENT_{event}`", notifications)
                for topic in ("workspaces", "lineage", "kafka", "recovery", "scheduled-tasks", "overview"):
                    self.assertIn("../resident-tasks/", package[f"skills/{topic}/SKILL.md"].decode())

    def test_resident_python_example_needs_no_credentials_or_sdk_offline(self):
        example = runpy.run_path(str(sync.SOURCE / "skills/resident-tasks/scripts/batch_example.py"))
        example["self_test"]()
        transform = example["transform_batch"]
        self.assertEqual(transform([SimpleNamespace(value='{"items":["甲","乙"]}'.encode())]),
                         [["甲".encode(), "乙".encode()]])
        for invalid in (b"", b"{}", b'{"skip":"false"}', b'{"items":[1]}', b"\xff"):
            with self.subTest(record=invalid), self.assertRaises(ValueError):
                transform([SimpleNamespace(value=invalid)])

    def test_portal_access_only_exposes_confirmed_group_and_grant_changes(self):
        queries = {"portal_access_resolve", "portal_group_list", "portal_group_get",
                   "portal_access_get", "portal_access_preview"}
        writes = {"portal_group_create", "portal_group_patch", "portal_group_delete", "portal_access_patch"}
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)
                commands = json.loads(package["hooks/command-tools.json"])
                self.assertEqual({name for name in commands if name.startswith("portal_")}, writes)
                guide = package["skills/portal-access/SKILL.md"].decode()
                index = package["skills/portal-access/references/tools.md"].decode()
                rows = {}
                for line in index.splitlines():
                    if line.startswith("| `"):
                        cells = [cell.strip() for cell in line.strip("|").split("|")]
                        rows[cells[0].strip("`")] = cells
                self.assertEqual(set(rows), queries | writes)
                _, effect, _, required, optional = rows["portal_access_preview"]
                self.assertIn("预览", effect)
                self.assertEqual(required, "`action`")
                self.assertEqual({field.strip("`") for field in optional.split()}, {
                    "groupId", "name", "userIds", "addReportIds", "removeReportIds", "addFolderIds",
                    "addGroupIds", "removeGroupIds", "copyFromUserId",
                })
                self.assertEqual(rows["portal_access_resolve"][3], "`emails`")
                self.assertEqual(rows["portal_group_get"][3], "`groupId`")
                for tool in queries | writes:
                    self.assertIn(f"`{tool}`", guide)
                    self.assertIn("管理端超级管理员", rows[tool][2])
                for tool in writes:
                    _, effect, _, required, optional = rows[tool]
                    self.assertEqual(effect, "命令·确认")
                    self.assertEqual(set(required.split()), {"`confirmed`", "`previewToken`"})
                    self.assertEqual(optional, "`attemptId`")

    def test_packages_have_disjoint_names_and_correct_servers(self):
        names = set()
        base = json.loads((sync.SOURCE / ".codex-plugin/plugin.json").read_text())
        for plugin, (label, url) in sync.ENVIRONMENTS.items():
            generated = sync.generated_files(plugin)
            servers = json.loads(generated[".mcp.json"])["mcpServers"]
            self.assertEqual(servers, {plugin: {"url": url}})
            manifest = json.loads(generated[".codex-plugin/plugin.json"])
            self.assertEqual(
                manifest["interface"]["shortDescription"],
                label + " · " + base["interface"]["shortDescription"],
            )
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

    def test_sql_query_examples_require_explicit_import_opt_in(self):
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)

                def query_example(reference):
                    doc = package[f"skills/apis/references/{reference}.md"].decode()
                    for block in re.findall(r"```json\n(.*?)\n```", doc, re.DOTALL):
                        example = json.loads(block)
                        if isinstance(example, dict) and "allowImportSource" in example:
                            return example
                    self.fail(f"Missing import setting in {reference}")

                query = query_example("read-query")
                self.assertIn("sql", query)
                self.assertIs(query["queryEnabled"], True)
                self.assertIs(query["allowImportSource"], False)
                opt_in = query_example("import-source")
                self.assertEqual(set(opt_in), {"queryEnabled", "allowImportSource"})
                self.assertIs(opt_in["queryEnabled"], True)
                self.assertIs(opt_in["allowImportSource"], True)

    def test_failure_diagnosis_does_not_offer_manual_resolution(self):
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                files = sync.generated_files(plugin)
                text = "\n".join(value.decode() for key, value in files.items()
                                 if key.endswith((".md", ".json")))
                self.assertFalse(set(re.findall(r"\b[a-z][a-z0-9_]+\b", text)) & RETIRED_RESOLUTION_TOOLS)
                self.assertNotIn("待核对", text)
                self.assertNotIn("needs_verification", text)
                commands = set(json.loads(files["hooks/command-tools.json"]))
                for read in ("doris_operation_get", "doris_stream_load_get", "native_read_leases_page",
                             "scheduled_task_run_get", "scheduled_task_import_evidence", "data_etl_run_batches"):
                    self.assertIn("| `" + read + "` | 查询 |", text)
                    self.assertNotIn(read, commands)
                for action in ("data_etl_run_replay", "notification_delivery_resend",
                               "scheduled_task_restore", "scheduled_task_run_now"):
                    self.assertIn(action, commands)
                for entry in ("recovery", "scheduled-tasks", "overview", "task-planning"):
                    self.assertIn("references/import-failures.md", files[f"skills/{entry}/SKILL.md"].decode())
                guide = files["skills/recovery/references/import-failures.md"].decode()
                table = files["skills/scheduled-tasks/references/tools.md"].decode()
                evidence, = (row for row in table.splitlines() if row.startswith("| `scheduled_task_import_evidence`"))
                for field in ("windowStart", "windowEnd", "transactionId", "operationId",
                              "sourceConnectionId", "sourceRuntimeGeneration"):
                    self.assertIn(field, evidence)
                for field in ("scheduled_task_import_evidence", "scheduled_task_api_steps",
                              "operation_log_list", "data_api_call_list", "sourceDatabase",
                              "sourceConnectionId", "sourceRuntimeGeneration", "windowStart", "windowEnd",
                              "transactionId", "operationId", "writeEffect=unconfirmed",
                              "doris_stream_connect_failed", "data_import_visibility_pending",
                              "connection.doris_stream.transport", "connection.doris_stream.settlement"):
                    self.assertIn(field, guide)
                # Complete, partial and indeterminate data require independent decisions.
                self.assertIn("数据已齐，无需补数", guide)
                self.assertIn("证据不足或重复风险无法排除", guide)
                self.assertLess(guide.index("获得用户对本次方案的明确授权"), guide.index("只补仍缺失"))
                self.assertIn("补后剩余", guide)

    def test_scheduled_task_selection_routes_to_matching_commands(self):
        routes = {
            "DATA_IMPORT": ("scheduled_task_create", "SQL_QUERY"),
            "API_EXECUTE": ("scheduled_task_api_create", "SQL_EXECUTE"),
            "DATA_NOTIFICATION": ("scheduled_task_notice_create", "SQL_QUERY"),
            "WORKSPACE_SCRIPT": ("scheduled_task_workspace_create", None),
        }
        for plugin in sync.ENVIRONMENTS:
            package = sync.generated_files(plugin)
            commands = set(json.loads(package["hooks/command-tools.json"]))
            standards = package["skills/development-standards/SKILL.md"].decode()
            scheduled = package["skills/scheduled-tasks/SKILL.md"].decode()
            self.assertIn("## 定时任务选型", standards)
            for kind, (tool, api_type) in routes.items():
                with self.subTest(plugin=plugin, kind=kind):
                    rows = [line for line in standards.splitlines() if line.startswith("|") and f"`{kind}`" in line]
                    self.assertEqual(len(rows), 1)
                    create_tools = re.findall(r"`(scheduled_task_(?:\w+_)?create)`", rows[0])
                    self.assertEqual(create_tools, [tool])
                    self.assertIn(tool, commands)
                    self.assertIn(f"`{tool}`", scheduled)
                    if api_type:
                        self.assertIn(f"`{api_type}`", rows[0])
            for skill in ("scheduled-tasks", "workspaces", "apis", "doris-tables", "task-planning"):
                with self.subTest(plugin=plugin, skill=skill):
                    entry = package[f"skills/{skill}/SKILL.md"].decode()
                    self.assertIn("](../development-standards/SKILL.md#定时任务选型)", entry)

    def test_each_module_is_reachable_from_the_decision_guide(self):
        for plugin in sync.ENVIRONMENTS:
            package = sync.generated_files(plugin)
            path = "skills/development-standards/references/decision-guide.md"
            guide = package[path].decode()
            folders = {p.split("/")[1] for p in package if p.endswith("/SKILL.md")}
            found = {"development-standards"}
            for target in re.findall(r"\]\(([^)]+)\)", guide):
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target.split("#")[0]))
                if resolved.startswith("skills/"):
                    self.assertIn(resolved, package)
                    found.add(resolved.split("/")[1])
            self.assertEqual(found, folders, plugin)

    def test_shard_example_keeps_selection_and_identity_separate(self):
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)
                directory = "skills/development-standards/references/"
                page = package[directory + "table-mapping.md"].decode()
                examples = [json.loads(x) for x in re.findall(r"```json\n(.*?)\n```", page, re.DOTALL)]
                first, = (x for x in examples if "additionalSources" in x)
                steps = [first, *first["additionalSources"]]
                pairs = {}
                for step in steps:
                    self.assertEqual(step["apiId"], first["apiId"])
                    self.assertNotIn("sourceDatabase", step["params"])
                    parameter = step["params"]["shardId"]
                    self.assertEqual(parameter["source"], "STATIC")
                    pairs[step["sourceDatabase"]] = json.loads(parameter["valueJSON"])
                self.assertEqual(len(pairs), len(steps))
                self.assertEqual(len(set(pairs.values())), len(steps))
                self.assertTrue(all(type(x) is int for x in pairs.values()))
                self.assertIn("#{shardId}", page)
                for skill in ("apis", "scheduled-tasks", "doris-imports", "doris-scheduled-jobs", "doris-tables"):
                    entry = package[f"skills/{skill}/SKILL.md"].decode()
                    self.assertIn("../development-standards/references/table-mapping.md", entry)

    def test_import_check_example_uses_raw_names_without_writes(self):
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)
                guide = package["skills/scheduled-tasks/references/import-checks.md"].decode()
                self.assertIn("`scheduled_task_import_target_check`", guide)
                self.assertNotIn("scheduled_task_import_target_check", json.loads(package["hooks/command-tools.json"]))
                examples = re.findall(r"```json\n(.*?)\n```", guide, re.DOTALL)
                request, response = map(json.loads, examples)
                self.assertEqual(set(request), {"connectionId", "database", "table", "sourceColumnNames"})
                names = request["sourceColumnNames"]
                self.assertTrue(set(response["keyColumns"]).issubset(names))
                self.assertNotIn(response["sequenceColumn"], names)
                self.assertEqual(response["sourceColumnCheck"], {
                    "matches": False, "missing": [response["sequenceColumn"]],
                })
                for field in ("missing", "duplicateIndexes", "unexpectedIndexes", "unwritableIndexes"):
                    self.assertIn(f"`{field}`", guide)

    def test_each_skill_routes_to_planning(self):
        for plugin in sync.ENVIRONMENTS:
            generated = sync.generated_files(plugin)
            workflow = "skills/task-planning/SKILL.md"
            self.assertIn(workflow, generated)
            for path, content in generated.items():
                if path.endswith("/SKILL.md") and path != workflow:
                    with self.subTest(plugin=plugin, path=path):
                        self.assertIn("](../task-planning/SKILL.md)", content.decode())

    def test_deletion_guide_covers_registered_resource_removals(self):
        suffixes = ("_delete", "_archive", "_drop", "_remove")
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                package = sync.generated_files(plugin)
                commands = json.loads(package["hooks/command-tools.json"])
                expected = {tool for tool in commands if tool.endswith(suffixes)}
                self.assertTrue(expected)
                folder = "skills/task-planning/"
                guide = "references/destructive-changes.md"
                self.assertIn(f"]({guide})", package[folder + "SKILL.md"].decode())
                # Compare actual command identifiers, independent of prose and section order.
                names = package[folder + guide].decode().split("`")[1::2]
                documented = {name for name in names if name.endswith(suffixes)}
                self.assertEqual(expected, documented)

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


def invoke_hook(root, event, mode, env, *, powershell=False):
    config = json.loads((root / "hooks/hooks.json").read_bytes())
    groups = config["hooks"][event["hook_event_name"]]
    handler, = [h for g in groups for h in g["hooks"] if h["command"].endswith(" " + mode)]
    command = handler["commandWindows" if os.name == "nt" else "command"]
    # Exercise the distributed command, including shell selection and UTF-8 pipes.
    if powershell:
        command = ["powershell.exe", "-NoProfile", "-Command", command]
    result = subprocess.run(command, shell=not powershell, env=env, timeout=handler["timeout"],
                            input=json.dumps(event, ensure_ascii=False).encode(), capture_output=True, check=True)
    if result.stderr:
        raise AssertionError(result.stderr[:200])
    return json.loads(result.stdout.decode("utf-8"))


class HookPackagingTest(unittest.TestCase):
    def test_all_targets_and_commands_are_packaged(self):
        for plugin in sync.ENVIRONMENTS:
            hooks = sync.ROOT / "plugins" / plugin / "hooks"
            self.assertEqual({p.name for p in (hooks / "bin").iterdir()}, set(sync.build_hooks.TARGETS))
            self.assertFalse(list(hooks.glob("*.py")))
            config = json.loads((hooks / "hooks.json").read_bytes())
            self.assertEqual({k: len(v) for k, v in config["hooks"].items()},
                             {"PreToolUse": 2, "PostToolUse": 1, "Stop": 1})
            for groups in config["hooks"].values():
                for group in groups:
                    handler, = group["hooks"]
                    mode = handler["command"].split()[-1]
                    self.assertIn(mode, ("knowledge-review", "local-file"))
                    self.assertIn(mode, handler["commandWindows"])
                    self.assertNotRegex(json.dumps(handler), r"python|py -3|\.py\b")

    def test_installed_path_and_utf8_pipes(self):
        with tempfile.TemporaryDirectory(prefix="安装 路径 & ", dir=os.environ["TMPDIR"]) as tmp:
            root = Path(tmp) / "plugin"
            shutil.copytree(sync.ROOT / "plugins/dev-data-platform", root)
            env = dict(os.environ, PLUGIN_ROOT=str(root), PLUGIN_DATA=str(Path(tmp) / "状态"))
            if os.name != "nt":
                env["PATH"] = "/nonexistent"
            text = "中文 ✅ <>&\r\n"
            (Path(tmp) / "脚本.txt").write_bytes(text.encode())
            event = {"hook_event_name": "PreToolUse", "cwd": tmp,
                     "tool_name": "mcp__dev_data_platform__workspace_node_save",
                     "tool_input": {"contentFile": "脚本.txt", "revision": 9007199254740993}}
            for ps in ([False, True] if os.name == "nt" else [False]):
                result = invoke_hook(root, event, "local-file", env, powershell=ps)
                self.assertEqual(result["hookSpecificOutput"]["updatedInput"],
                                 {"content": text, "revision": 9007199254740993})


class KnowledgeReviewHookTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="knowledge-hooks-", dir=os.environ["TMPDIR"])
        self.addCleanup(self.temp.cleanup)
        self.data = Path(self.temp.name) / "plugin-data"

    def invoke(self, plugin, event, *, data=True):
        root = sync.ROOT / "plugins" / plugin
        env = dict(os.environ, PLUGIN_ROOT=str(root))
        if data:
            env["PLUGIN_DATA"] = str(self.data)
        else:
            env.pop("PLUGIN_DATA", None)
        return invoke_hook(root, event, "knowledge-review", env)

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
                groups = config["hooks"][event]
                matcher = next(group["matcher"] for group in groups if "knowledge-review" in json.dumps(group))
                for command in commands:
                    self.assertRegex(prefix + command, matcher)
                for query in ("identity_me", "knowledge_search", "connection_tables", "sql_console_query_start",
                              "data_api_query_checked", "workspace_runs", "portal_access_resolve", "portal_group_list",
                              "portal_group_get", "portal_access_get", "portal_access_preview", "unknown_future_tool",
                              "lineage_resolve", "lineage_trace", "lineage_review", "lineage_changes_get",
                              "lineage_change_preview", "resident_task_status", "resident_run_log",
                              "resident_task_request_get"):
                    self.assertIsNone(re.match(matcher, prefix + query), (plugin, event, query))
                other = "prod-data-platform" if plugin.startswith("dev-") else "dev-data-platform"
                self.assertIsNone(re.match(matcher, "mcp__" + other.replace("-", "_") + "__data_api_create"))
                self.assertRegex(prefix + "sql_console_execute", matcher)

    def test_local_file_hook_matches_supported_etl_and_workspace_writes(self):
        for plugin in sync.ENVIRONMENTS:
            root = sync.ROOT / "plugins" / plugin
            config = json.loads((root / "hooks/hooks.json").read_text())
            group = next(group for group in config["hooks"]["PreToolUse"] if "local-file" in json.dumps(group))
            prefix = "mcp__" + plugin.replace("-", "_") + "__"
            for tool in ("data_etl_task_create", "data_etl_task_patch", "workspace_node_create", "workspace_node_save"):
                self.assertRegex(prefix + tool, group["matcher"])
            for tool in (
                "data_etl_task_delete",
                "data_etl_task_list",
                "data_api_create",
                "workspace_node_create_binary",
                "workspace_node_save_binary",
            ):
                self.assertIsNone(re.match(group["matcher"], prefix + tool))

    def test_retired_tools_and_receipt_reads_leave_no_hook_state(self):
        reads = {"scheduled_task_import_evidence", "data_etl_run_batches", "doris_operation_get"}
        for plugin in sync.ENVIRONMENTS:
            for event in ("PreToolUse", "PostToolUse"):
                for tool in sorted(RETIRED_RESOLUTION_TOOLS | reads):
                    with self.subTest(plugin=plugin, event=event, tool=tool):
                        self.assertEqual(self.invoke(plugin, self.event(plugin, tool, kind=event)), {})
            self.assertEqual(self.invoke(plugin, self.stop()), {})
            self.assertFalse((self.data / "knowledge-review").exists())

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
        self.assertIn("dev-data-platform-lineage", result["reason"])
        self.assertFalse(list(state.glob("*.lineage")))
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
        self.assertIn("结果未知都不能证明变更生效", result["reason"])
        self.assertEqual(self.invoke(plugin, self.stop(active=True)), {})
        self.assertEqual(self.invoke(plugin, self.event(plugin, "connection_list", turn="query-turn", kind="PreToolUse")), {})
        self.assertEqual(self.invoke(plugin, self.stop(turn="query-turn")), {})

    def test_lineage_queries_and_maintenance_do_not_request_another_lineage_review(self):
        for plugin in sync.ENVIRONMENTS:
            for tool in ("lineage_change_preview", "lineage_resolve", "lineage_trace", "lineage_review", "lineage_changes_get"):
                self.assertEqual(self.invoke(plugin, self.event(plugin, tool)), {})
            self.assertEqual(self.invoke(plugin, self.stop()), {})
            for tool in ("lineage_change_apply_checked", "knowledge_patch", "data_api_cache_clear",
                         "portal_access_patch", "user_create", "workspace_run_start", "scheduled_task_run_now",
                         "resident_task_stop_checked", "resident_task_restart_checked"):
                with self.subTest(plugin=plugin, tool=tool):
                    self.assertEqual(self.invoke(plugin, self.event(plugin, tool, turn=tool)), {})
                    reason = self.invoke(plugin, self.stop(turn=tool))["reason"]
                    self.assertIn(plugin + "-business-knowledge", reason)
                    self.assertNotIn("-lineage", reason)
                    self.assertIn("主动查重并在授权内维护", reason)
                    self.assertNotIn("lineage_change_apply_checked", reason)

    def test_lineage_review_scope_and_authorization(self):
        for plugin in sync.ENVIRONMENTS:
            hooks = sync.ROOT / "plugins" / plugin / "hooks"
            triggers = json.loads((hooks / "lineage-tools.json").read_text())
            self.assertTrue({"data_api_publish", "report_publish_compact", "data_etl_task_patch",
                             "scheduled_task_update_safe", "scheduled_task_api_create", "scheduled_task_workspace_create",
                             "workspace_node_save", "workspace_publish", "sql_console_execute", "doris_sql_execute",
                             "connection_update", "workspace_update",
                             "doris_scheduled_job_create", "doris_routine_load_stop_checked"} <= set(triggers))
            for tool in triggers:
                with self.subTest(plugin=plugin, tool=tool):
                    self.assertEqual(self.invoke(plugin, self.event(plugin, tool, turn=tool)), {})
                    result = self.invoke(plugin, self.stop(turn=tool))
                    self.assertEqual(result["decision"], "block")
                    for text in (plugin + "-business-knowledge", plugin + "-lineage", "主动创建和更新", "lineage_resolve",
                                 "lineage_change_preview", "lineage_change_apply_checked", "双向复查",
                                 "持续授权", "无变化不写", "授权不足主动提出具体方案",
                                 "未明确要求线上时不连接线上", "不重放", "区分草稿与发布"):
                        self.assertIn(text, result["reason"])

    def test_mixed_review_keeps_scope_once_per_environment(self):
        dev, prod = "dev-data-platform", "prod-data-platform"
        for plugin, tool in ((dev, "user_update"), (prod, "knowledge_patch"), (dev, "workspace_publish"),
                             (dev, "lineage_change_apply_checked"), (dev, "knowledge_patch")):
            self.assertEqual(self.invoke(plugin, self.event(plugin, tool, kind="PreToolUse")), {})
        self.assertNotIn("-lineage", self.invoke(prod, self.stop())["reason"])
        self.assertIn(dev + "-lineage", self.invoke(dev, self.stop(active=True))["reason"])
        self.assertEqual(self.invoke(dev, self.event(dev, "lineage_change_apply_checked")), {})
        self.assertEqual(self.invoke(dev, self.stop(active=True)), {})

    def test_portal_preview_does_not_trigger_review_but_applying_does(self):
        for plugin in sync.ENVIRONMENTS:
            with self.subTest(plugin=plugin):
                preview = self.event(plugin, "portal_access_preview", turn="preview")
                self.assertEqual(self.invoke(plugin, preview), {})
                self.assertEqual(self.invoke(plugin, self.stop(turn="preview")), {})
                apply = self.event(plugin, "portal_access_patch", turn="apply", kind="PreToolUse")
                self.assertEqual(self.invoke(plugin, apply), {})
                self.assertEqual(self.invoke(plugin, self.stop(turn="apply"))["decision"], "block")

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


class LocalFileInputHookTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="local-file-hook-", dir=os.environ["TMPDIR"])
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name) / "workspace"
        self.workspace.mkdir()

    def invoke(self, plugin, tool, tool_input):
        root = sync.ROOT / "plugins" / plugin
        event = {
            "hook_event_name": "PreToolUse",
            "cwd": str(self.workspace),
            "tool_name": "mcp__" + plugin.replace("-", "_") + "__" + tool,
            "tool_input": tool_input,
        }
        env = dict(os.environ, PLUGIN_ROOT=str(root))
        return invoke_hook(root, event, "local-file", env)

    def create_input(self, *, file=None, inline=None, confirmed=True):
        config = {
            "name": "task", "inputTopic": "in", "outputTopic": "out", "encoding": "UTF8",
            "startPosition": "EARLIEST", "metadataMode": "PRESERVE",
            "maxBatchMessages": 128, "batchWaitMs": 0,
        }
        if file is not None:
            config["transformConfigFile"] = file
        if inline is not None:
            config["transformConfig"] = inline
        return {"requestId": "a" * 32, "config": config, "confirmed": confirmed}

    def workspace_input(self, tool, *, file=None, inline=None, kind="file", confirmed=None):
        value = {
            "workspaceId": "a" * 32,
            "id": "b" * 32,
            "requestId": "c" * 32,
            "parentId": "d" * 32,
            "name": "main.py",
            "kind": kind,
            "draftRevision": 1,
        }
        if tool == "workspace_node_save":
            value.update({"id": "e" * 32, "draftRevision": 2, "revision": 1})
            value.pop("parentId")
            value.pop("name")
            value.pop("kind")
        if file is not None:
            value["contentFile"] = file
        if inline is not None:
            value["content"] = inline
        if confirmed is not None:
            value["confirmed"] = confirmed
        return value

    def test_expands_create_and_patch_and_removes_file_field(self):
        mapping = 'root = this.raw\n# "中文" and quotes\n'
        (self.workspace / "mapping.blobl").write_bytes(mapping.encode())
        for plugin in sync.ENVIRONMENTS:
            result = self.invoke(plugin, "data_etl_task_create", self.create_input(file="mapping.blobl"))
            output = result["hookSpecificOutput"]
            self.assertEqual(output["permissionDecision"], "allow")
            self.assertEqual(output["updatedInput"]["config"]["transformConfig"], mapping)
            self.assertNotIn("transformConfigFile", output["updatedInput"]["config"])
            self.assertNotIn(mapping, output["permissionDecisionReason"])

            patch = {
                "id": "b" * 32, "revision": 1, "requestId": "c" * 32,
                "patch": {"transformConfigFile": "mapping.blobl"}, "confirmed": True,
            }
            result = self.invoke(plugin, "data_etl_task_patch", patch)
            updated = result["hookSpecificOutput"]["updatedInput"]["patch"]
            self.assertEqual(updated["transformConfig"], mapping)
            self.assertNotIn("transformConfigFile", updated)

    def test_inline_unrelated_and_unconfirmed_inputs_are_not_expanded(self):
        self.assertEqual(self.invoke("dev-data-platform", "data_etl_task_create", self.create_input(inline="root = this.raw")), {})
        self.assertEqual(self.invoke("dev-data-platform", "data_etl_task_delete", {"id": "a" * 32}), {})
        result = self.invoke("dev-data-platform", "data_etl_task_create", self.create_input(file="missing.blobl", confirmed=False))
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        both = self.invoke("dev-data-platform", "data_etl_task_create", self.create_input(file="missing.blobl", inline="root = this.raw"))
        self.assertEqual(both["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_rejects_absolute_outside_symlink_invalid_utf8_and_oversize(self):
        outside = Path(self.temp.name) / "outside.blobl"
        outside.write_text("root = this.raw", encoding="utf-8")
        invalid = self.workspace / "invalid.blobl"
        invalid.write_bytes(b"\xff")
        oversized = self.workspace / "oversized.blobl"
        oversized.write_bytes(b"x" * (512 * 1024 + 1))
        empty = self.workspace / "empty.blobl"
        empty.touch()
        directory = self.workspace / "mapping-directory"
        directory.mkdir()
        for path in (outside, invalid, oversized, empty, directory, "../outside.blobl"):
            result = self.invoke("dev-data-platform", "data_etl_task_create", self.create_input(file=str(path)))
            self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        if hasattr(os, "symlink"):
            target = self.workspace / "target.blobl"
            target.write_text("root = this.raw", encoding="utf-8")
            link = self.workspace / "link.blobl"
            try:
                link.symlink_to(target)
            except OSError:
                return
            result = self.invoke("dev-data-platform", "data_etl_task_create", self.create_input(file="link.blobl"))
            self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_expands_workspace_create_and_save_without_confirmation(self):
        content = "print('中文')\n# local file input\n"
        (self.workspace / "main.py").write_bytes(content.encode())
        for plugin in sync.ENVIRONMENTS:
            for tool in ("workspace_node_create", "workspace_node_save"):
                with self.subTest(plugin=plugin, tool=tool):
                    result = self.invoke(plugin, tool, self.workspace_input(tool, file="main.py"))
                    output = result["hookSpecificOutput"]
                    self.assertEqual(output["permissionDecision"], "allow")
                    self.assertEqual(output["updatedInput"]["content"], content)
                    self.assertNotIn("contentFile", output["updatedInput"])
                    self.assertNotIn("confirmed", output["updatedInput"])
                    self.assertNotIn(content, output["permissionDecisionReason"])

    def test_workspace_empty_file_and_ten_mib_limit(self):
        (self.workspace / "empty.py").touch()
        (self.workspace / "limit.py").write_bytes(b"x" * (10 << 20))
        (self.workspace / "oversized.py").write_bytes(b"x" * ((10 << 20) + 1))
        for tool in ("workspace_node_create", "workspace_node_save"):
            with self.subTest(tool=tool):
                empty = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="empty.py"))
                self.assertEqual(empty["hookSpecificOutput"]["updatedInput"]["content"], "")

                limit = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="limit.py"))
                self.assertEqual(limit["hookSpecificOutput"]["permissionDecision"], "allow")
                self.assertEqual(len(limit["hookSpecificOutput"]["updatedInput"]["content"]), 10 << 20)

                oversized = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="oversized.py"))
                self.assertEqual(oversized["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_workspace_rejects_oversized_encoded_body_without_echo(self):
        (self.workspace / "escaped.py").write_bytes(b"NO_ECHO" + b"\n" * (8 << 20))
        tool = "workspace_node_save"
        reply = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="escaped.py"))
        self.assertEqual(reply["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertNotIn("NO_ECHO", json.dumps(reply))

    def test_workspace_two_mib_text_and_symlinked_parent(self):
        folder = self.workspace / "files"
        folder.mkdir()
        body = "a" * ((2 << 20) - 6) + "中文"
        (folder / "sample.txt").write_text(body, encoding="utf-8")
        for tool in ("workspace_node_create", "workspace_node_save"):
            output = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="files/sample.txt"))["hookSpecificOutput"]
            self.assertEqual(output["updatedInput"]["content"], body)
            self.assertNotIn("contentFile", output["updatedInput"])
        try:
            (self.workspace / "alias").symlink_to(folder, target_is_directory=True)
        except OSError:
            return
        tool = "workspace_node_save"
        output = self.invoke("prod-data-platform", tool, self.workspace_input(tool, file="alias/sample.txt"))
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_workspace_rejects_directory_conflicts_and_unsafe_files(self):
        outside = Path(self.temp.name) / "outside.py"
        outside.write_text("print('outside')", encoding="utf-8")
        invalid = self.workspace / "invalid.py"
        invalid.write_bytes(b"\xff")
        nul = self.workspace / "nul.py"
        nul.write_bytes(b"print('x')\x00")
        directory = self.workspace / "directory"
        directory.mkdir()
        for tool in ("workspace_node_create", "workspace_node_save"):
            with self.subTest(tool=tool, case="directory"):
                result = self.invoke(
                    "dev-data-platform",
                    tool,
                    self.workspace_input(tool, file="main.py", kind="directory"),
                )
                self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
            with self.subTest(tool=tool, case="conflict"):
                result = self.invoke(
                    "dev-data-platform",
                    tool,
                    self.workspace_input(tool, file="main.py", inline="print('inline')"),
                )
                self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
            for path in (str(outside), "../outside.py", "invalid.py", "nul.py", "directory", ""):
                with self.subTest(tool=tool, path=path):
                    result = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file=path))
                    self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")
        if hasattr(os, "symlink"):
            target = self.workspace / "target.py"
            target.write_text("print('target')", encoding="utf-8")
            link = self.workspace / "link.py"
            try:
                link.symlink_to(target)
            except OSError:
                return
            for tool in ("workspace_node_create", "workspace_node_save"):
                with self.subTest(tool=tool, path="link.py"):
                    result = self.invoke("dev-data-platform", tool, self.workspace_input(tool, file="link.py"))
                    self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
