"""Score the recorded answers in cases.json using exact equality."""

import json
from pathlib import Path

ARMS = ("none", "notes", "hunchlog")
FIELDS = {"id", "batch", "group", "task", "expected", "answers"}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def valid_value(value):
    items = value if isinstance(value, list) else [value]
    # JSON booleans compare equal to 0 and 1 in Python.
    return all(type(item) in (str, int) for item in items)


def parse_cases(source):
    cases = json.loads(source, object_pairs_hook=unique_object)
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected a nonempty array of cases")
    seen = set()
    for index, case in enumerate(cases, 1):
        if not isinstance(case, dict) or case.keys() != FIELDS:
            raise ValueError(f"Invalid fields in case {index}")
        for key in ("id", "group", "task"):
            if not isinstance(case[key], str) or not case[key].strip():
                raise ValueError(f"Invalid {key} in case {index}")
        case_id = case["id"]
        if case_id in seen:
            raise ValueError(f"Duplicate case ID {case_id}")
        seen.add(case_id)
        if case["batch"] not in ("P", "Q"):
            raise ValueError(f"Invalid batch in {case_id}")
        answers = case["answers"]
        if not isinstance(answers, dict) or answers.keys() != set(ARMS):
            raise ValueError(f"Invalid answer keys in {case_id}")
        if not all(map(valid_value, [case["expected"], *answers.values()])):
            raise ValueError(f"Invalid expected value or answer in {case_id}")
    return cases


def score(cases):
    hits = [
        {arm: case["answers"][arm] == case["expected"] for arm in ARMS}
        for case in cases
    ]
    counts = {arm: sum(row[arm] for row in hits) for arm in ARMS}
    paired = {}
    for arm in ("none", "notes"):
        # Both correct and both incorrect count as ties.
        deltas = [row["hunchlog"] - row[arm] for row in hits]
        paired[arm] = (deltas.count(1), deltas.count(0), deltas.count(-1))
    return counts, paired


def report(label, cases):
    counts, paired = score(cases)
    totals = "  ".join(f"{arm}={n}/{len(cases)}" for arm, n in counts.items())
    pairs = "  ".join(f"vs {arm} {w}/{t}/{l}" for arm, (w, t, l) in paired.items())
    print(f"{label} | {totals} | {pairs}")


if __name__ == "__main__":
    try:
        cases = parse_cases(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SystemExit(f"Cannot load cases.json: {error}")
    print("Correct / total | Hunchlog wins / ties / losses")
    for field in ("group", "batch"):
        for name in sorted({case[field] for case in cases}):
            report(f"{field} {name}", [case for case in cases if case[field] == name])
    report("overall", cases)
