"""Check documentation with the same fixtures the code uses."""

import json
import re
import unittest
from pathlib import Path

from hunchlog.demo import demo

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_replay_data(self):
        text = (ROOT / "docs" / "demo.html").read_text(encoding="utf8")
        line = next(x for x in text.splitlines() if x.startswith("const replay="))
        self.assertEqual(json.loads(line[len("const replay=") : -1]), demo())
        self.assertIn("default-src 'none'", text)

    def test_local_links_and_setup(self):
        for path in ROOT.rglob("*.md"):
            if any(s.startswith((".", "build")) for s in path.relative_to(ROOT).parts):
                continue
            text = path.read_text(encoding="utf8")
            for dest in re.findall(r"\]\(([^)]+)\)", text):
                if ":" in dest or dest.startswith("#"):
                    continue
                self.assertTrue((path.parent / dest).exists(), str(dest))
            if path.name.startswith("README"):
                block = re.search(r"\x60{3}json\n(.*?)\n\x60{3}", text, re.DOTALL)
                config = json.loads(block.group(1))["mcpServers"]["hunchlog"]
                self.assertEqual(config["args"][-1], "serve")
