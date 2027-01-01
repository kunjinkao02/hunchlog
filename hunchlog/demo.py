"""Run a real counterexample and a fresh transfer test, entirely in memory."""

import csv
import io

from .core import Ledger


def demo():
    clean = "Jo Lee,42,active"
    first = '"Lee, Jo",42,active'
    fresh = '"Sam ""Sammy""\nLi",18,active'
    with Ledger(":memory:") as db:
        db.save(
            "csv-row",
            "Read three fields from a CSV record",
            "One record, no header",
            "Split the text on commas.",
            "Exactly three fields and an intact name.",
            "Stop if the number of fields changes.",
            "A single clean export.",
            clean,
            "recipe",
        )
        t1 = db.predict(
            "csv-row",
            1,
            "quoted-comma",
            "A comma split keeps each field intact.",
            "More than three fields or a broken name.",
            "3 fields; full name Lee, Jo",
        )
        fields = first.split(",")
        if fields == ["Lee, Jo", "42", "active"]:
            raise RuntimeError("the example no longer reproduces the fault")
        db.verify(
            t1["id"],
            "rejected",
            "blocked",
            f"{len(fields)} fields; the first name was split.",
            "method",
        )
        blocked = db.search("CSV")["matches"][0]["state"]
        revision = db.revise(
            "csv-row",
            1,
            "A separator inside quotes belongs to the field.",
            steps="Use csv.reader on a newline-preserving stream and require exactly one record.",
            stop_if="Stop for parse errors, wrong row count, wrong field count or changed content.",
        )

        def parse(text):
            return list(csv.reader(io.StringIO(text, newline=""), strict=True))

        regression = parse(first)
        if regression != [["Lee, Jo", "42", "active"]]:
            raise RuntimeError("the old case still fails")
        t2 = db.reuse(
            "csv-row",
            2,
            "embedded-newline",
            "Quoted line breaks and escaped quotes survive.",
            "The reader splits the row or changes the name.",
            "1 row; 3 fields; exact name, id and status",
            "New row with escaped quotes and a line break in the name.",
        )
        actual = parse(fresh)
        expected = [['Sam "Sammy"\nLi', "18", "active"]]
        if actual != expected:
            raise RuntimeError("the revised method failed on the new case")
        result = db.verify(
            t2["id"],
            "supported",
            "partial",
            "1 row, 3 fields; exact match. Import approval pending.",
        )
        return {
            "clean": clean.split(","),
            "input": first,
            "split": fields,
            "before": blocked,
            "after_revision": revision["state"],
            "regression": regression[0],
            "fresh_input": fresh,
            "fresh_result": actual[0],
            "finding": result["finding"],
            "task_status": result["task_status"],
            "status": db.status(),
        }


def walkthrough():
    d = demo()
    return "\n".join(
        [
            "HUNCHLOG   /   Can a CSV preview trust a comma split?",
            "",
            f"01  PREDICT   3 fields in {d['input']}",
            f"02  REJECT    {len(d['split'])} fields. Method v1 is {d['before']}.",
            f"03  REVISE    Switch to csv.reader. Method v2: {d['after_revision']}.",
            f"04  REGRESS   Old example now parses as {d['regression']!r}.",
            f"05  TRANSFER  New quoted, multiline name: {d['fresh_result']!r}.",
            "",
            f"Prediction: {d['finding']}   |   Task: {d['task_status']} (approval pending)",
            "In-memory demo. No database or network needed.",
        ]
    )
