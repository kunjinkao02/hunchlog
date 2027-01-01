"""Command line for Hunchlog. Use --db explicitly to keep projects isolated."""

import argparse
import inspect
import json
import sqlite3
import sys
from pathlib import Path

from . import __version__
from .core import TOOLS, Ledger


def main(argv=None):
    p = argparse.ArgumentParser(prog="hunchlog", description=__doc__)
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--db", help="local SQLite file, required except for demo and tools")
    p.add_argument("action", choices=("demo", "tools", "serve", *TOOLS))
    p.add_argument("payload", nargs="?", help="JSON object or - for stdin")
    p.add_argument("--json", action="store_true", help="return the demo as JSON")
    args = p.parse_args(argv)
    if args.action in ("tools", "demo", "serve") and args.payload is not None:
        p.error("unexpected payload")
    if args.action == "demo":
        from .demo import demo, walkthrough

        print(json.dumps(demo(), ensure_ascii=False, indent=2) if args.json else walkthrough())
        return 0
    if args.action == "tools":
        for name in TOOLS:
            fn = getattr(Ledger, name)
            print(name + str(inspect.signature(fn)).replace("self, ", "").replace("(self)", "()"))
            print("  " + fn.__doc__)
        return 0
    if not args.db or not args.db.strip() or args.db == ":memory:":
        p.error("set --db to a file path")
    path = Path(args.db).expanduser().resolve()
    try:
        if args.action == "serve":
            from .server import build_server

            with Ledger(path):
                pass
            build_server(path).run(transport="stdio")
            return 0
        raw = sys.stdin.buffer.read().decode("utf-8-sig") if args.payload == "-" else args.payload
        payload = json.loads(raw if raw is not None else "{}")
        if not isinstance(payload, dict):
            raise TypeError("expected a JSON object")
        with Ledger(path) as db:
            data = getattr(db, args.action)(**payload)
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, TypeError, sqlite3.Error, OSError, RuntimeError) as exc:
        print(f"hunchlog: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
