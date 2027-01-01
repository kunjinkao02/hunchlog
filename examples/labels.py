"""Run after installation with: python examples/labels.py"""

from hunchlog import Ledger


def run():
    with Ledger(":memory:") as ledger:
        ledger.save(
            "label-id",
            "Preserve label IDs",
            "One ID per line",
            "Convert to integers.",
            "Exact text match",
            "Any character changes",
            "Synthetic fixture",
            "45",
        )
        trial = ledger.predict(
            "label-id",
            1,
            "numeric",
            "All ID characters survive conversion.",
            "Any character changes.",
            "Exact match for every value",
        )
        first = ["007", "5"]
        observed = [str(int(value)) for value in first]
        assert observed != first
        ledger.verify(trial["id"], "rejected", "blocked", f"{first} became {observed}", "method")
        ledger.revise("label-id", 1, "Preserve leading zeroes", steps="Read each line as text.")
        assert "\n".join(first).splitlines() == first
        second = ledger.reuse(
            "label-id",
            2,
            "mixed",
            "Letters and zeroes survive import.",
            "Any mismatch.",
            "Exact match for both IDs.",
            "New alphanumeric IDs",
        )
        actual = "0W\nA02".splitlines()
        if actual != ["0W", "A02"]:
            raise RuntimeError("transfer test failed")
        ledger.verify(second["id"], "supported", "completed", f"Both IDs preserved: {actual}")
        return ledger.status()


if __name__ == "__main__":
    print(run())
