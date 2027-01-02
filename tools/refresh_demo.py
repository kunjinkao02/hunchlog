"""Refresh the static walkthrough from the executable demo."""

import json
import sys
from importlib import import_module
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
demo = import_module("hunchlog.demo").demo

page = root / "docs" / "index.html"
s = page.read_text(encoding="utf-8")
start = s.index("const replay=") + len("const replay=")
end = s.index(";\n", start)
value = json.dumps(demo(), ensure_ascii=False).replace("<", r"\u003c")
page.write_text(s[:start] + value + s[end:], encoding="utf-8", newline="\n")
