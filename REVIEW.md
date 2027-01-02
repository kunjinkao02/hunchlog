# Release checks · 0.1.0

The maintainer tests were followed by separate AI reviews of the state machine and the public archive. Human review, long-term trials and evidence of productivity gains remain open.

The [first agent comparison](experiments/01/report.md) reports task outcomes separately from the software checks below. You can [rescore the synthetic cases](experiments/01/score.py) locally.

## What broke during development

The first real stdio exchange returned the prediction ID under an extra `result` object. The next tool could not read the expected top-level ID. The adapter now exposes evaluated parameter and return types, including a string-keyed dictionary as its structured output. The test still reads the ID directly and passes it to the next call.

## Counterexample from review

The first candidate compared method text like a search query. A genuine fix from `%H:%m` (hour and month) to `%H:%M` (hour and minute) was rejected as identical. The same problem affected internal spaces in fixed-width output. Both regressions failed before the change. Method comparison now preserves case and internal spacing while trimming the edges. Case IDs still use the original duplicate check.

## Reproduce the checks

Run `python -m unittest discover -s tests -v` in the source directory. Install the MCP extra before running the suite for full coverage.

- A rejected method cannot start a new trial. A cosmetic note alone cannot reopen it. A revision does not inherit evidence.
- Reused case labels, stale versions and second verdicts fail. Two competing writers can record only one verdict for the same trial.
- A late result for an old version cannot mark the new version supported. A historical symptom can still find the revised rule.
- An agent can meet its prediction while a larger task is blocked. Misses, invalid experiments and inconclusive tests remain distinguishable.
- The stdio test starts a real process with a temporary database, exercises all nine tools, checks a rejection and tests a different fixture. It needs no model account.
- The offline walkthrough uses the same synthetic data as the executable demo. Tests compare the embedded observations with a fresh run.

The local test environment used Windows, Python 3.13 and Python MCP SDK 1.30. The CI workflow includes other Python versions for future checks. Publishing this workflow does not establish that those jobs have passed.

## Known limits

No software check establishes that a test actually occurred after a claim was logged, that a human reference is correct, or that two distinct case labels mean different inputs. See [the design notes](docs/DESIGN.md) for boundaries and a suggested comparison protocol.
