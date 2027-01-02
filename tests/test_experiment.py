import json
import runpy
import unittest
from pathlib import Path

EXPERIMENT = Path(__file__).resolve().parents[1] / "experiments" / "01"
module = runpy.run_path(str(EXPERIMENT / "score.py"))
parse_cases = module["parse_cases"]
score = module["score"]

CASE = {
    "id": "delivery",
    "batch": "Q",
    "group": "schedule",
    "task": "按顺序列出包裹数量和送达时间。",
    "expected": [3, "待确认"],
    "answers": {"none": ["3", "待确认"], "notes": [3, "???"], "hunchlog": [3, "待确认"]},
}


class ExperimentTests(unittest.TestCase):
    def test_exact_answers(self):
        counts, paired = score(parse_cases(json.dumps([CASE])))
        self.assertEqual(counts, {"none": 0, "notes": 0, "hunchlog": 1})
        self.assertEqual(paired, {"none": (1, 0, 0), "notes": (1, 0, 0)})

    def test_invalid_cases(self):
        for data in (
            {}, [], [None], [CASE, CASE], [dict(CASE, batch="R")],
            [dict(CASE, task=" ")], [dict(CASE, extra=0)],
            [{k: v for k, v in CASE.items() if k != "group"}],
            [dict(CASE, expected=True)], [dict(CASE, expected=3.0)],
            [dict(CASE, answers={"none": 0, "notes": 0})],
            [dict(CASE, answers=dict(CASE["answers"], notes=[False]))],
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_cases(json.dumps(data))

    def test_duplicate_keys(self):
        source = json.dumps([CASE])
        for key in ('"id"', '"notes"'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                parse_cases(source.replace(key, f"{key}: 0, {key}", 1))

    def test_recorded_results(self):
        cases = parse_cases((EXPERIMENT / "cases.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases), 24)
        counts, paired = score(cases)
        self.assertEqual(counts, {"none": 20, "notes": 24, "hunchlog": 22})
        self.assertEqual(paired, {"none": (4, 18, 2), "notes": (0, 22, 2)})


if __name__ == "__main__":
    unittest.main()
