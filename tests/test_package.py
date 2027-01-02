"""Check documentation with the same fixtures the code uses."""

import json
import re
import unittest
from pathlib import Path

from hunchlog.demo import demo

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    def test_replay_data(self):
        text = (ROOT / "docs" / "index.html").read_text(encoding="utf8")
        line = next(x for x in text.splitlines() if x.startswith("const replay="))
        self.assertEqual(json.loads(line[len("const replay=") : -1]), demo())
        self.assertIn("default-src 'none'", text)

    def test_pages_entry_and_old_link(self):
        docs = ROOT / "docs"
        self.assertTrue((docs / ".nojekyll").is_file())
        legacy = (docs / "demo.html").read_text(encoding="utf8")
        self.assertIn('href="index.html"', legacy)
        self.assertIn("location.hash", legacy)
        for filename, lang in [("README.md", "en"), ("README.zh-CN.md", "zh")]:
            readme = (ROOT / filename).read_text(encoding="utf8")
            self.assertIn(f"https://kunjinkao02.github.io/hunchlog/#{lang}", readme)

    def test_local_links_and_setup(self):
        for path in ROOT.rglob("*.md"):
            if any(s.startswith((".", "build")) for s in path.relative_to(ROOT).parts):
                continue
            text = path.read_text(encoding="utf8")
            for dest in re.findall(r"\]\(([^)]+)\)", text):
                if ":" in dest or dest.startswith("#"):
                    continue
                self.assertTrue((path.parent / dest).exists(), str(dest))

    def test_mcp_config_in_both_setup_guides(self):
        for name in ("README.md", "README.zh-CN.md"):
            text = (ROOT / name).read_text(encoding="utf8")
            block = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
            self.assertIsNotNone(block, name)
            config = json.loads(block.group(1))["mcpServers"]["hunchlog"]
            self.assertEqual(config["args"][-1], "serve")
