import concurrent.futures
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hunchlog import Ledger
from hunchlog.demo import demo

CARD = {
    "name": "invoice-id",
    "summary": "Keep invoice IDs intact",
    "scope": "Customer export",
    "steps": "Convert all identifiers to integers.",
    "criterion": "No changed identifiers",
    "stop_if": "Stop on an empty ID",
    "source": "Synthetic receipt",
    "example": "ID 32",
}
TEST = {
    "claim": "All invoice IDs survive conversion",
    "falsifier": "Any missing leading zero",
    "criterion": "All IDs identical to source",
}


def attempt(path, trial, verdict):
    with Ledger(path) as db:
        try:
            db.verify(trial, verdict, "partial", "same data")
            return True
        except ValueError:
            return False


class LedgerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "a ledger.sqlite3"
        self.db = Ledger(self.path)
        self.addCleanup(self.db.db.close)
        self.db.save(**CARD)

    def start(self, case="A"):
        return self.db.predict("invoice-id", 1, case, **TEST)["id"]

    def challenge(self):
        return self.db.verify(
            self.start(), "rejected", "blocked", "zero-padding was lost on 001", "method"
        )

    def fix(self):
        return self.db.revise("invoice-id", 1, "Preserve padding", steps="Keep as text")

    def test_case_sensitive_revision(self):
        self.db.save(**{**CARD, "name": "clock", "steps": "Use %H:%m"})
        t = self.db.predict(
            "clock", 1, "morning", "The clock shows minutes", "Month appears", "14:19"
        )
        self.db.verify(t["id"], "rejected", "blocked", "Got 14:08", "method")
        fixed = self.db.revise("clock", 1, "Minutes require an uppercase M", steps="Use %H:%M")
        self.assertEqual((fixed["version"], fixed["state"]), (2, "needs_retest"))
        self.assertEqual(
            [v["steps"] for v in self.db.show("clock")["versions"]], ["Use %H:%m", "Use %H:%M"]
        )

    def test_significant_whitespace_in_method(self):
        self.db.save(**{**CARD, "name": "fixed-width", "steps": "Write A B"})
        t = self.db.predict(
            "fixed-width", 1, "check", "B is in column 4", "B in column 3", "Column 4"
        )
        self.db.verify(t["id"], "rejected", "blocked", "B in column 3", "method")
        revised = self.db.revise("fixed-width", 1, "Preserve padding", steps="Write A  B")
        self.assertEqual(revised["steps"], "Write A  B")

    def test_separate_task_and_method(self):
        self.db.verify(
            self.start(), "supported", "blocked", "32 and 54 correct; export awaits approval"
        )
        s = self.db.status()
        self.assertEqual(s["findings"], {"supported": 1})
        self.assertEqual(s["tasks"], {"blocked": 1})

    def test_freeze_card_and_revision(self):
        self.challenge()
        with self.assertRaisesRegex(ValueError, "challenged"):
            self.start("B")
        with self.assertRaisesRegex(ValueError, "notes alone"):
            self.db.revise("invoice-id", 1, "typo", steps="  " + CARD["steps"] + "   ")
        self.assertEqual(self.db.status()["states"]["invoice-id"], "challenged")
        self.assertEqual(self.fix()["state"], "needs_retest")
        with self.assertRaisesRegex(ValueError, "stale"):
            self.fix()
        with self.assertRaisesRegex(ValueError, "use reuse"):
            self.db.predict("invoice-id", 2, "B", **TEST)
        self.assertEqual(self.db.show("invoice-id")["versions"][0]["steps"], CARD["steps"])

    def test_fresh_case_required(self):
        self.challenge()
        self.fix()
        for label in ("A", " a ", "Ａ"):
            with self.assertRaisesRegex(ValueError, "already used"):
                self.db.reuse("invoice-id", 2, label, adaptation="Different source", **TEST)
        t = self.db.reuse(
            "invoice-id",
            2,
            "B",
            "Strings preserve IDs",
            "Any changed ID",
            "Zero changes",
            "New export with spaces and padding",
        )
        self.db.verify(t["id"], "supported", "completed", "003 and A 2 unchanged")
        self.assertEqual(self.db.status()["states"]["invoice-id"], "supported")
        self.assertEqual(self.db.status()["reuse_trials"], 1)

    def test_late_results_keep_original_version(self):
        old = self.start("legacy")
        self.challenge()
        self.fix()
        result = self.db.verify(old, "supported", "completed", "32 survived")
        self.assertTrue(result["historical"])
        self.assertEqual(result["current_state"], "needs_retest")
        self.assertEqual(self.db.show("invoice-id")["versions"][0]["state"], "challenged")

    def test_historical_symptom_finds_current_method(self):
        self.challenge()
        self.fix()
        card = self.db.search("lost")["matches"][0]
        self.assertEqual((card["matched_trial_version"], card["version"]), (1, 2))

    def test_isolation_and_restart(self):
        self.start()
        with Ledger(self.path) as other:
            self.assertEqual(len(other.status()["pending"]), 1)
        with Ledger(":memory:") as other:
            self.assertEqual(other.status()["methods"], 0)
            self.assertEqual(other.search("invoice")["matches"], [])

    def test_no_duplicate_outcome_under_contention(self):
        trial = self.start()
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            done = [
                pool.submit(attempt, self.path, trial, x) for x in ("supported", "inconclusive")
            ]
        self.assertEqual(sum(f.result() for f in done), 1)
        self.assertEqual(len(self.db.status()["pending"]), 0)
        self.assertEqual(sum(self.db.status()["tasks"].values()), 1)

    def test_minimum_inputs_and_rollback(self):
        trial = self.start()
        for args in [
            ("rejected", "partial", "ID changed", ""),
            ("supported", "completed", "  ", ""),
            ("invalid", "open", "wrong setup", ""),
            ("supported", "completed", "ok", "unknown"),
        ]:
            with self.assertRaises(ValueError):
                self.db.verify(trial, *args)
        self.assertEqual(self.db.status()["pending"][0]["id"], trial)
        self.db.verify(trial, "invalid", "blocked", "input fixture missing")
        self.assertEqual(self.db.status()["states"]["invoice-id"], "untested")
        with self.assertRaises(ValueError):
            self.db.verify(trial, "supported", "completed", "second verdict")

    def test_duplicate_or_invalid_card(self):
        for replacement in (
            {},
            {"steps": " "},
            {"name": "a/b"},
            {"kind": "weird"},
            {"name": "other", "source": None},
        ):
            with self.assertRaises(ValueError):
                self.db.save(**{**CARD, **replacement})
        self.assertEqual(self.db.status()["methods"], 1)

    def test_non_english(self):
        self.db.save(**{**CARD, "name": "shipping", "summary": "批量处理发货记录"})
        self.assertEqual(self.db.search("发货")["matches"][0]["name"], "shipping")
        self.db.nomatch("別の課題", "different domain")
        self.assertEqual(self.db.status()["misses"], 1)

    def test_attempts_before_assessment(self):
        with self.assertRaises(ValueError):
            self.fix()
        with self.assertRaises(ValueError):
            self.db.reuse("invoice-id", 1, "B", adaptation="unassessed", **TEST)
        for version in (True, None, 0, 1.0):
            with self.assertRaises(ValueError):
                self.db.predict("invoice-id", version, "C", **TEST)

    def test_inconclusive_keeps_state(self):
        self.db.verify(
            self.start(), "inconclusive", "partial", "Only one of two expected rows arrived"
        )
        self.assertEqual(self.db.status()["states"]["invoice-id"], "untested")
        with self.assertRaises(ValueError):
            self.db.search("   ")
        with self.assertRaises(ValueError):
            self.db.search("invoice", limit=-1)

    def test_demo_is_stateless(self):
        data = demo()
        self.assertEqual(data["status"]["findings"], {"supported": 1, "rejected": 1})
        self.assertEqual(data["fresh_result"], ['Sam "Sammy"\nLi', "18", "active"])
        self.assertEqual(self.db.status()["findings"], {})

    def test_cli_json_and_errors(self):
        cmd = [sys.executable, "-B", "-X", "utf8", "-m", "hunchlog", "--db", str(self.path)]
        ok = subprocess.run(
            [*cmd, "search", "-"], input=b'{"query":"invoice"}', capture_output=True, check=False
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["matches"][0]["name"], "invoice-id")
        for args in (["show", "[]"], ["verify", "{bad"], ["status", '{"extra":4}'], ["delete"]):
            bad = subprocess.run([*cmd, *args], capture_output=True, check=False)
            self.assertNotEqual(bad.returncode, 0)
            self.assertNotIn(b"Traceback", bad.stderr)
