"""Small local ledger. All writes use SQLite transactions. No file or tool execution."""

import json
import re
import sqlite3
import unicodedata
import uuid
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone

DDL = """
CREATE TABLE IF NOT EXISTS methods (
  name TEXT NOT NULL, version INTEGER NOT NULL, data TEXT NOT NULL,
  reason TEXT NOT NULL, created TEXT NOT NULL, PRIMARY KEY(name, version)
);
CREATE TABLE IF NOT EXISTS trials (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, version INTEGER NOT NULL,
  case_id TEXT NOT NULL, claim TEXT NOT NULL, falsifier TEXT NOT NULL,
  criterion TEXT NOT NULL, adaptation TEXT, created TEXT NOT NULL,
  UNIQUE(name, case_id),
  FOREIGN KEY(name, version) REFERENCES methods(name, version)
);
CREATE TABLE IF NOT EXISTS results (
  trial TEXT PRIMARY KEY REFERENCES trials(id),
  finding TEXT NOT NULL CHECK (finding IN ('supported','rejected','inconclusive','invalid')),
  task_status TEXT NOT NULL CHECK (task_status IN ('completed','partial','blocked')),
  evidence TEXT NOT NULL, failure_kind TEXT, recorded TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS misses (
  id TEXT PRIMARY KEY, query TEXT NOT NULL, context TEXT NOT NULL, created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS by_method ON trials(name,version);
"""
FIELDS = ("scope", "steps", "criterion", "stop_if")
OUTCOMES = ("supported", "rejected", "inconclusive", "invalid")
CAUSES = ("method", "precondition", "environment", "unknown")


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def clean(value, label="text", limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\0" in value:
        raise ValueError(f"{label} must be nonblank text, at most {limit} characters")
    return value.strip()


def identifier(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", name):
        raise ValueError("use a lowercase slug for name (1–64 characters)")
    return name


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def keywords(text):
    """Unicode words plus overlapping Han pairs, without a tokenizer dependency."""
    text = normalize(text)
    segments = re.findall(r"[\u3400-\u9fff]+|[^\W_]+", re.sub(r"([\u3400-\u9fff]+)", r" \1 ", text))
    terms = set(segments)
    for word in segments:
        if "\u3400" <= word[0] <= "\u9fff":
            terms.update(word[i : i + 2] for i in range(len(word) - 1))
    return terms


class Ledger:
    """One connection per ledger. Open a fresh one per worker or MCP invocation."""

    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=8, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(DDL)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    @contextmanager
    def _transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def _latest(self, name, version=None):
        row = self.db.execute(
            "SELECT * FROM methods WHERE name=? ORDER BY version DESC LIMIT 1", (identifier(name),)
        ).fetchone()
        if not row:
            raise ValueError("unknown method")
        if version is not None and (type(version) is not int or row["version"] != version):
            raise ValueError("stale or invalid version; read the current method again")
        return self._card(row)

    def _card(self, row):
        counts = Counter(
            r[0]
            for r in self.db.execute(
                """SELECT coalesce(r.finding,'pending') FROM trials t
               LEFT JOIN results r ON t.id=r.trial WHERE name=? AND version=?""",
                (row["name"], row["version"]),
            )
        )
        if counts["rejected"]:
            state = "challenged"
        elif counts["supported"]:
            state = "supported"
        elif row["version"] > 1:
            state = "needs_retest"
        else:
            state = "untested"
        return {
            "name": row["name"],
            "version": row["version"],
            "state": state,
            **json.loads(row["data"]),
            "reason": row["reason"],
            "created": row["created"],
            "counts": dict(counts),
        }

    def save(
        self,
        name: str,
        summary: str,
        scope: str,
        steps: str,
        criterion: str,
        stop_if: str,
        source: str,
        example: str,
        kind: str = "pattern",
    ) -> dict[str, object]:
        """Save v1 of a method with scope, procedure, stop signal, source and example. Use a short ASCII slug."""
        identifier(name)
        if kind not in ("pattern", "principle", "recipe", "pitfall"):
            raise ValueError("kind must be pattern, principle, recipe or pitfall")
        data = {
            "summary": summary,
            "scope": scope,
            "steps": steps,
            "criterion": criterion,
            "stop_if": stop_if,
            "source": source,
            "example": example,
            "kind": kind,
        }
        data = {k: clean(v, k) for k, v in data.items()}
        with self._transaction():
            if self.db.execute("SELECT 1 FROM methods WHERE name=?", (name,)).fetchone():
                raise ValueError("method already exists; use revise")
            self.db.execute(
                "INSERT INTO methods VALUES(?,1,?,?,?)",
                (name, json.dumps(data, ensure_ascii=False), "initial", stamp()),
            )
            return self._latest(name)

    def search(self, query: str, limit: int = 5) -> dict[str, object]:
        """Find current methods by symptom or keyword. Read scope, state and stop_if before acting."""
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("limit must be between 1 and 20")
        needles = keywords(clean(query, "query", 256))
        if not needles:
            raise ValueError("enter at least one word")
        journal = {}
        for trial in self.db.execute("""SELECT name,version,claim,falsifier,evidence FROM trials t
                       JOIN results r ON t.id=r.trial WHERE finding!='invalid'"""):
            words = keywords(" ".join(trial[k] for k in ("claim", "falsifier", "evidence")))
            overlap = len(needles & words)
            if overlap:
                journal[trial["name"]] = max(
                    journal.get(trial["name"], (0, 0)), (overlap, trial["version"])
                )
        hits = []
        for row in self.db.execute("""SELECT * FROM methods JOIN
             (SELECT name,MAX(version) version FROM methods GROUP BY name) USING(name,version)"""):
            data = json.loads(row["data"])
            title = keywords(row["name"] + " " + data["summary"])
            text = keywords(" ".join(data.values()))
            matched, source_version = journal.get(row["name"], (0, 0))
            score = 3 * len(needles & title) + len(needles & text) + matched
            if score:
                hits.append((score, row, source_version))
        hits.sort(key=lambda v: (-v[0], v[1]["name"]))
        return {
            "matches": [
                dict(self._card(r), matched_trial_version=v or None) for _, r, v in hits[:limit]
            ]
        }

    def show(self, name: str) -> dict[str, object]:
        """Read all versions and their predictions, including late results on earlier versions."""
        self._latest(name)
        rows = self.db.execute("SELECT * FROM methods WHERE name=? ORDER BY version", (name,))
        cards = [self._card(row) for row in rows]
        trials = self.db.execute(
            """SELECT t.*,r.finding,r.task_status,r.evidence,r.failure_kind,r.recorded
          FROM trials t LEFT JOIN results r ON r.trial=t.id WHERE name=? ORDER BY t.rowid""",
            (name,),
        )
        return {"versions": cards, "trials": [dict(t) for t in trials]}

    def predict(
        self, name: str, version: int, case_id: str, claim: str, falsifier: str, criterion: str
    ) -> dict[str, object]:
        """Before acting, log a checkable prediction against v1 and a fresh case ID. Use reuse for revised methods."""
        return self._begin(name, version, case_id, claim, falsifier, criterion, None)

    def reuse(
        self,
        name: str,
        version: int,
        case_id: str,
        claim: str,
        falsifier: str,
        criterion: str,
        adaptation: str,
    ) -> dict[str, object]:
        """Start a new test of a previously assessed method. Explain what differs in this case."""
        return self._begin(
            name, version, case_id, claim, falsifier, criterion, clean(adaptation, "adaptation")
        )

    def _begin(self, name, version, case_id, claim, falsifier, criterion, adaptation):
        case = normalize(clean(case_id, "case_id", 160))
        fields = [clean(v) for v in (claim, falsifier, criterion)]
        if type(version) is not int:
            raise ValueError("integer version required")
        with self._transaction():
            card = self._latest(name, version)
            if card["state"] == "challenged":
                raise ValueError("challenged version; revise the method before testing again")
            if version > 1 and not adaptation:
                raise ValueError("use reuse with a fresh case to retest a revision")
            if (
                adaptation
                and not self.db.execute(
                    """SELECT 1 FROM trials t JOIN results r
                ON t.id=r.trial WHERE name=? AND finding IN ('supported','rejected')""",
                    (name,),
                ).fetchone()
            ):
                raise ValueError("reuse requires a prior supported or rejected trial")
            if self.db.execute(
                "SELECT 1 FROM trials WHERE name=? AND case_id=?", (name, case)
            ).fetchone():
                raise ValueError("case_id already used for this method; choose a new case")
            uid = uuid.uuid4().hex
            self.db.execute(
                "INSERT INTO trials VALUES(?,?,?,?,?,?,?,?,?)",
                (uid, name, version, case, *fields, adaptation, stamp()),
            )
            return dict(self.db.execute("SELECT * FROM trials WHERE id=?", (uid,)).fetchone())

    def verify(
        self, trial: str, finding: str, task_status: str, evidence: str, failure_kind: str = ""
    ) -> dict[str, object]:
        """Record one observation. Finding: supported/rejected/inconclusive/invalid. Task: completed/partial/blocked. Rejections need method/precondition/environment/unknown."""
        if finding not in OUTCOMES or task_status not in ("completed", "partial", "blocked"):
            raise ValueError("invalid finding or task_status")
        if finding == "rejected" and failure_kind not in CAUSES:
            raise ValueError("rejections require failure_kind: " + "/".join(CAUSES))
        if finding != "rejected" and failure_kind != "":
            raise ValueError("only rejections accept failure_kind")
        with self._transaction():
            row = self.db.execute("SELECT * FROM trials WHERE id=?", (clean(trial),)).fetchone()
            if not row or row["id"] != trial:
                raise ValueError("unknown trial")
            if self.db.execute("SELECT 1 FROM results WHERE trial=?", (trial,)).fetchone():
                raise ValueError("trial already assessed")
            self.db.execute(
                "INSERT INTO results VALUES(?,?,?,?,?,?)",
                (
                    trial,
                    finding,
                    task_status,
                    clean(evidence, "evidence"),
                    failure_kind or None,
                    stamp(),
                ),
            )
            current = self._latest(row["name"])
            return {
                "trial": trial,
                "name": row["name"],
                "version": row["version"],
                "finding": finding,
                "task_status": task_status,
                "current_state": current["state"],
                "historical": current["version"] != row["version"],
            }

    def revise(
        self,
        name: str,
        version: int,
        reason: str,
        scope: str | None = None,
        steps: str | None = None,
        criterion: str | None = None,
        stop_if: str | None = None,
    ) -> dict[str, object]:
        """Create the next version. Explain the evidence and change at least one method field."""
        with self._transaction():
            self._latest(name, version)
            if type(version) is not int:
                raise ValueError("integer version required")
            row = self.db.execute(
                "SELECT data FROM methods WHERE name=? AND version=?", (name, version)
            ).fetchone()
            data = json.loads(row["data"])
            if not self.db.execute(
                """SELECT 1 FROM trials t JOIN results r ON t.id=r.trial
                  WHERE name=? AND finding IN ('supported','rejected')""",
                (name,),
            ).fetchone():
                raise ValueError("test the first version before revising it")
            # Method text may contain case-sensitive tokens or fixed-width fields.
            # Only trim its edges. Keep search and case-ID normalization separate.
            before = tuple(data[k] for k in FIELDS)
            for k, v in zip(FIELDS, (scope, steps, criterion, stop_if)):
                if v is not None:
                    data[k] = clean(v, k)
            if tuple(data[k] for k in FIELDS) == before:
                raise ValueError(
                    "change scope, steps, criterion or stop_if; notes alone do not count"
                )
            self.db.execute(
                "INSERT INTO methods VALUES(?,?,?,?,?)",
                (
                    name,
                    version + 1,
                    json.dumps(data, ensure_ascii=False),
                    clean(reason, "reason"),
                    stamp(),
                ),
            )
            return self._latest(name)

    def nomatch(self, query: str, context: str) -> dict[str, object]:
        """Log a search without a usable method, including why the results did not fit."""
        uid = uuid.uuid4().hex
        self.db.execute(
            "INSERT INTO misses VALUES(?,?,?,?)", (uid, clean(query), clean(context), stamp())
        )
        return {"miss": uid}

    def status(self) -> dict[str, object]:
        """Review pending work, current method states, findings and task outcomes as separate counts."""
        names = [r[0] for r in self.db.execute("SELECT DISTINCT name FROM methods ORDER BY name")]
        cards = [self._latest(n) for n in names]
        pending = [
            dict(r)
            for r in self.db.execute("""SELECT t.id,t.name,t.version,t.case_id
              FROM trials t LEFT JOIN results r ON r.trial=t.id WHERE r.trial IS NULL ORDER BY t.rowid""")
        ]
        results = self.db.execute("SELECT finding,task_status FROM results").fetchall()
        return {
            "methods": len(names),
            "states": {c["name"]: c["state"] for c in cards},
            "pending": pending,
            "findings": dict(Counter(r[0] for r in results)),
            "tasks": dict(Counter(r[1] for r in results)),
            "misses": self.db.execute("SELECT count(*) FROM misses").fetchone()[0],
            "reuse_trials": self.db.execute(
                "SELECT count(*) FROM trials WHERE adaptation IS NOT NULL"
            ).fetchone()[0],
        }


TOOLS = ("save", "search", "predict", "verify", "revise", "reuse", "nomatch", "show", "status")
