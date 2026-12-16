# SPDX-License-Identifier: AGPL-3.0-or-later
# Memoryfile reference tests — LoopLord AI Research Lab, Bonn — 2026
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import memoryfile as mf  # noqa: E402

TEMPLATE = os.path.join(HERE, "..", "templates", "memoryfile.template.json")
TOOL = os.path.join(HERE, "memoryfile.py")


class MemoryfileTests(unittest.TestCase):
    def setUp(self):
        self.data = mf.load(TEMPLATE)

    def test_template_validates(self):
        self.assertEqual(mf.validate(self.data), [])

    def test_tampering_old_entry_breaks_chain(self):
        bad = copy.deepcopy(self.data)
        bad["chain"][0]["lebensbuch"] = "rewritten history"
        errors = mf.validate(bad)
        self.assertTrue(any("previous_hash" in e for e in errors), errors)

    def test_missing_required_field(self):
        bad = copy.deepcopy(self.data)
        del bad["identitaet"]["werte"]
        self.assertTrue(mf.validate(bad))

    def test_append_produces_valid_chain(self):
        data = copy.deepcopy(self.data)
        entry = mf.append(data, "new day", session_id="s-test")
        self.assertEqual(entry["version"], len(data["chain"]))
        self.assertEqual(entry["previous_hash"], mf.entry_hash(data["chain"][-2]))
        self.assertEqual(mf.validate(data), [])

    def test_cli_append_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.json")
            mf.save(path, self.data)
            run = lambda *a: subprocess.run([sys.executable, TOOL, *a], capture_output=True,
                                            text=True, encoding="utf-8")
            r = run("append", path, "--lebensbuch", "Fehler bleiben drin ✨")
            self.assertEqual(r.returncode, 0, r.stdout)
            r = run("validate", path)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertEqual(len(mf.load(path)["chain"]), len(self.data["chain"]) + 1)

    def test_boot_contains_identity_and_newest_entry(self):
        out = mf.boot_slice(self.data, 1234)
        self.assertIn(self.data["identitaet"]["wer_ich_bin"], out)
        self.assertIn(self.data["chain"][-1]["lebensbuch"], out)
        self.assertNotIn(self.data["chain"][0]["lebensbuch"], out)
        self.assertIn("entries: 2", out)

    def test_boot_warns_on_big_jumpfile(self):
        data = copy.deepcopy(self.data)
        data["jumpfile"]["stand"] = "x" * (13 * 1024)
        self.assertIn("WARNING", mf.boot_slice(data))


if __name__ == "__main__":
    unittest.main()
