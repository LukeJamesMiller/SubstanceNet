"""Master owner controls stay explicit, private, and separate from old ledgers."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from substancenet_master_controls import (
    CONTROL_FIELDS, DEFAULT_CONTROLS, parse_markdown_controls, read_local_controls,
    resolve_controls, update_local_controls,
)


class MasterOwnerControlsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.state = self.root / "private-state"
        self.defaults = dict(DEFAULT_CONTROLS)

    def table(self, rows):
        return ("# User Overrides\n\n## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n"
                + "\n".join("| " + name + " | " + value + " |" for name, value in rows)
                + "\n\n## Instructions\nHistorical budget_usd 650 is prose.\n")

    def test_current_markdown_settings_and_historical_prose_remain_separate(self):
        parsed = parse_markdown_controls(self.table([
            ("Action", "pause"), ("Run budget USD", "60"), ("Project budget USD", "200"),
            ("Max workers", "12"), ("Workers", "8"), ("Shell seconds", "15"),
            ("GitHub seconds", "120"), ("Max model calls", "none"),
            ("Reasoning effort", "high"), ("Acknowledged credential incidents", "da57bab")]))
        self.assertEqual(parsed, {"action": "pause", "budget_usd": 60.0, "project_budget_usd": 200.0,
            "max_workers": 12, "requested_workers": 8, "shell_seconds": 15.0,
            "github_seconds": 120.0, "max_model_calls": None})
        self.assertEqual(parse_markdown_controls(self.table([("Workers", "auto")])),
                         {"requested_workers": None})

    def test_markdown_typos_duplicates_and_invalid_values_fail(self):
        for rows in ([('Run budget USD', 'nan')], [('Max workers', '1.5')],
                     [('Workers', '0')], [('Budegt USD', '60')],
                     [('Run budget USD', '30'), ('budget_usd', '60')]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                parse_markdown_controls(self.table(rows))
        with self.assertRaises(ValueError):
            parse_markdown_controls(self.table([]) + '\n## Supervisor Settings\n')

    def test_reads_create_nothing_and_ignore_legacy_cleanup_controls(self):
        self.assertEqual(read_local_controls(self.state)["settings"], {})
        result = resolve_controls(self.defaults, {}, self.state)
        self.assertEqual(result["controls"]["budget_usd"], 30.0)
        self.assertFalse(self.state.exists())
        old = self.state / "census" / "owner-controls.json"
        old.parent.mkdir(parents=True)
        old.write_text(json.dumps({"version": 1, "settings": {
            "budget_usd": 900, "project_budget_usd": 1200, "action": "stop"}}))
        before = old.read_bytes()
        result = resolve_controls(self.defaults, {}, self.state)
        self.assertEqual((result["controls"]["action"], result["controls"]["budget_usd"],
                          result["controls"]["project_budget_usd"]), ("run", 30.0, 200.0))
        self.assertEqual(old.read_bytes(), before)
        self.assertFalse((self.state / "parquet-master").exists())

    def test_local_markdown_compatibility_precedence_and_use_github(self):
        remote = {"budget_usd": 60, "action": "pause", "requested_workers": 6}
        update_local_controls(self.state, {"budget_usd": 50, "action": "run"},
                              defaults=self.defaults, remote_settings=remote)
        result = resolve_controls(self.defaults, remote, self.state)
        self.assertEqual(result["controls"]["budget_usd"], 50)
        self.assertEqual(result["controls"]["action"], "run")
        self.assertEqual(result["controls"]["requested_workers"], 6)
        self.assertEqual(result["sources"]["budget_usd"], "local")
        self.assertEqual(result["sources"]["requested_workers"], "github")
        self.assertEqual(result["sources"]["project_budget_usd"], "compatibility")
        self.assertEqual(result["local_fields"], ["action", "budget_usd"])
        update_local_controls(self.state, clear_fields=CONTROL_FIELDS,
                              defaults=self.defaults, remote_settings=remote)
        result = resolve_controls(self.defaults, remote, self.state)
        self.assertEqual(result["controls"]["budget_usd"], 60)
        self.assertEqual(result["controls"]["action"], "pause")
        self.assertEqual(result["local_fields"], [])

    def test_pause_does_not_erase_or_reissue_budget_and_repeated_budget_is_a_new_request(self):
        first = update_local_controls(self.state, {"budget_usd": 60, "project_budget_usd": 250})
        before = resolve_controls(self.defaults, {}, self.state)
        paused = update_local_controls(self.state, {"action": "pause"})
        after_pause = resolve_controls(self.defaults, {}, self.state)
        self.assertEqual(paused["settings"]["budget_usd"], 60)
        self.assertEqual(before["field_revisions"]["budget_usd"], after_pause["field_revisions"]["budget_usd"])
        repeated = update_local_controls(self.state, {"budget_usd": 60})
        self.assertNotEqual(first["field_revisions"]["budget_usd"], repeated["field_revisions"]["budget_usd"])
        self.assertEqual(first["field_revisions"]["project_budget_usd"], repeated["field_revisions"]["project_budget_usd"])
        after_repeat = resolve_controls(self.defaults, {}, self.state)
        self.assertNotEqual(after_pause["revision"], after_repeat["revision"])
        self.assertEqual(before["field_revisions"]["max_workers"], after_repeat["field_revisions"]["max_workers"])

    def test_budget_update_preserves_ledger_and_private_file_permissions(self):
        ledger = self.state / "parquet-master" / "accounting" / "parquet-master-v1" / "spending.sqlite3"
        ledger.parent.mkdir(parents=True)
        ledger.write_bytes(b"existing charges and reservations")
        update_local_controls(self.state, {"budget_usd": 60, "project_budget_usd": 200})
        self.assertEqual(ledger.read_bytes(), b"existing charges and reservations")
        path = self.state / "parquet-master" / "owner-controls.json"
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(read_local_controls(self.state)["budget_epoch"], "parquet-master-v1")

    def test_invalid_updates_preserve_previous_request(self):
        update_local_controls(self.state, {"budget_usd": 40})
        path = self.state / "parquet-master" / "owner-controls.json"
        before = path.read_bytes()
        for updates in ({"budget_usd": 0}, {"project_budget_usd": float('inf')},
                        {"max_workers": True}, {"requested_workers": 9},
                        {"max_model_calls": -1}, {"shell_seconds": 0}, {"budget_epoch": "cleanup"}):
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                update_local_controls(self.state, updates, defaults=self.defaults)
            self.assertEqual(path.read_bytes(), before)

    def test_explicit_worker_ceiling_and_zero_call_cap(self):
        update_local_controls(self.state, {"max_workers": 12, "requested_workers": 10,
                                         "max_model_calls": 0}, defaults=self.defaults)
        result = resolve_controls(self.defaults, {}, self.state)
        self.assertEqual(result["controls"]["requested_workers"], 10)
        self.assertEqual(result["controls"]["max_model_calls"], 0)
        with self.assertRaises(ValueError):
            update_local_controls(self.state, {"max_workers": 8}, defaults=self.defaults)
        update_local_controls(self.state, {"requested_workers": "auto", "max_workers": 8,
                                         "max_model_calls": "none"}, defaults=self.defaults)
        result = resolve_controls(self.defaults, {}, self.state)
        self.assertIsNone(result["controls"]["requested_workers"])
        self.assertIsNone(result["controls"]["max_model_calls"])

    def test_wrong_stage_documents_and_compatibility_defaults_are_rejected(self):
        with self.assertRaises(ValueError):
            resolve_controls({"version": 1, "budget_epoch": "storage-cleanup", "budget_usd": 900}, {}, self.state)
        with self.assertRaises(ValueError):
            resolve_controls({"budget_usd": 900}, {}, self.state)
        path = self.state / "parquet-master" / "owner-controls.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"version": 1, "budget_epoch": "cleanup", "settings": {"budget_usd": 900}}))
        before = path.read_bytes()
        with self.assertRaises(ValueError):
            update_local_controls(self.state, {"budget_usd": 60})
        self.assertEqual(path.read_bytes(), before)

    def test_concurrent_named_updates_are_not_lost(self):
        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = [executor.submit(update_local_controls, self.state, values) for values in (
                {"budget_usd": 60}, {"project_budget_usd": 300}, {"action": "pause"})]
            for future in futures:
                future.result()
        self.assertEqual(read_local_controls(self.state)["settings"], {
            "budget_usd": 60.0, "project_budget_usd": 300.0, "action": "pause"})

    def test_failed_atomic_replace_leaves_previous_request_readable(self):
        update_local_controls(self.state, {"budget_usd": 60})
        before = read_local_controls(self.state)
        with patch("substancenet_master_controls.os.replace", side_effect=OSError("fixture failure")), self.assertRaises(OSError):
            update_local_controls(self.state, {"budget_usd": 90})
        self.assertEqual(read_local_controls(self.state), before)
        self.assertFalse(list((self.state / "parquet-master").glob(".owner-controls-*")))

    def test_controls_symlink_is_rejected_without_overwriting_target(self):
        path = self.state / "parquet-master" / "owner-controls.json"
        path.parent.mkdir(parents=True)
        target = self.root / "unrelated.json"
        target.write_text("retained original")
        path.symlink_to(target)
        with self.assertRaises(ValueError):
            update_local_controls(self.state, {"budget_usd": 60})
        self.assertEqual(target.read_text(), "retained original")


if __name__ == "__main__":
    unittest.main()
