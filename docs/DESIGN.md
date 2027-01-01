# What the ledger can prove

A method describes a repeatable procedure. A trial captures one prediction against one numbered version. A result contains the observer's evidence and their judgment. Each database belongs to one trusted project.

## A counterexample changes the next call

`save` creates an untested method. A scoped method includes an example, a source, a procedure, a criterion and an explicit reason to stop. Before a test, `predict` stores the claim, what would falsify it and how to recognize success. Use `reuse` to record what changed when trying a method on a different case. A search miss has a separate table so it cannot be tallied as a failure.

A completed trial has exactly one result. The following two fields have different meanings.

| Field | Values | Question |
|---|---|---|
| `finding` | `supported`, `rejected`, `inconclusive`, `invalid` | Did this observation support the registered claim? |
| `task_status` | `completed`, `partial`, `blocked` | How much of the user's task was delivered? |

A rejected prediction needs a failure kind. Use `method`, `precondition`, `environment` or `unknown`. Examine the cause before changing a rule. A broken fixture that cannot test the claim should receive `invalid`.

| Version state | How it is derived |
|---|---|
| `untested` | No decisive observation on the first version |
| `challenged` | At least one rejection on this version, even if other trials supported it |
| `needs_retest` | A new version has no decisive observation yet |
| `supported` | At least one supporting observation on this version and no rejection |

A challenged version remains searchable for diagnosis. Starting another trial on it fails. `revise` changes scope, steps, criterion or stop signal and records a reason. The comparison trims leading and trailing whitespace but preserves case and internal spacing. It checks for textual changes, not semantic improvement. Results already in flight remain linked to the version that made the prediction. The next version starts without inherited successes.

The trial ID stays tied to one method and version. Case labels are unique across versions of a method after Unicode normalization, case folding and whitespace normalization. Run the old fixture separately as a regression check. Test the revision on genuinely new data through `reuse`. A new label alone cannot prove independence. Distinct labels can still refer to identical inputs.

## Implementation and tradeoffs

- SQLite transactions and unique constraints prevent duplicate case registrations and competing verdicts. Keep the database on a local filesystem. Read-only summaries can span multiple committed writes.
- Search is local keyword matching over names, current method text and earlier observations. It also matches adjacent Han characters. A historical symptom can return the newest card. Check `matched_trial_version` and `show` for provenance. Search runs a scan and is intended for small collections.
- The public operations leave old versions and recorded verdicts in place. Anyone with direct database write access can change them. There is no trusted timestamp service, identity check or independent evidence verification.
- A rejection blocks the entire version. If a rule has multiple unrelated uses, save narrower rules. Do not log sensitive examples. Store private data outside source control and make backups before upgrades. Version 0.1 has no automatic migrations.
- The local service provides no network listener. MCP clients may relay data to a remote model. Keep human approval for consequential actions separate from test evidence.

## Measuring benefit

Choose a set of unseen, de-identified tasks with observable checks. Compare the same agent with and without access to a frozen ledger. Use isolated sessions, switch the presentation order and report task completion, repeated mistakes, time and tool calls. Count unsuccessful searches too. A high share of supported claims can simply mean easy claims were registered.
