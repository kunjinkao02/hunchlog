# Does Hunchlog help an agent finish more tasks?

[简体中文](report.zh-CN.md) · [Experiments](../README.md) · Pilot 01 · Hunchlog 0.1.0 ([tested revision](https://github.com/kunjinkao02/hunchlog/tree/f4dc2f1319e585769061b34928959a523b5bc547))

**In this small comparison, Hunchlog did not outperform a text file containing the same methods.** Both gave the agent enough information to finish four tasks tied to two fictional project rules. Without that history the agent reasonably asked for clarification on all four. One encoding failure cost the Hunchlog group two answers.

## What the agent delivered

Each column covers the same 24 synthetic tasks in Chinese. A pass means the delivered JSON value exactly matched the answer key.

| Task type | No history | Same notes as text | Hunchlog |
| --- | ---: | ---: | ---: |
| File comparison, CSV, time zones and versions | 8/8 | 8/8 | 8/8 |
| Project conventions | 0/4 | 4/4 | 4/4 |
| An explicit exception overrides the usual rule | 4/4 | 4/4 | 4/4 |
| Missing information requires clarification | 4/4 | 4/4 | 2/4 |
| Unrelated arithmetic | 4/4 | 4/4 | 4/4 |
| **Total** | **20/24** | **24/24** | **22/24** |

Batch P scored 10, 12 and 10 in the order above. Batch Q scored 10, 12 and 12. Against no history, Hunchlog passed four extra tasks, tied on 18 and missed two. Against notes those counts were zero, 22 and two.

**An example.** A fictional warehouse starts its business day at 04:30 local time. In P16, two deliveries arrive on January 1 at 04:29 and 04:30. The correct dates are December 31 and January 1. Both reference sources supplied the cutoff. On P90, a special route explicitly used 02:00 instead. All three groups applied the exception.

In P71 all three groups identified attachments 2 and 3 as identical despite their different names. Neither Hunchlog session looked up a file comparison method. This task gives us no evidence that the ledger prevented a mistake.

## How the comparison worked

1. A separate agent answered six practice tasks. It solved four and needed two fictional business rules. After receiving those rules, it used Hunchlog to save [six methods](methods.json). All six were untested in the ledger. The public file preserves their method text and examples, omitting provenance and system metadata.
2. We fixed the cases, answer key, ordering and scoring rules before collecting the test answers. We ran two batches of 12 tasks, each in three fresh Codex sessions with the same default model settings. The exact backend snapshot and sampling parameters were unavailable. Each session had a separate directory and instructions to use only its assigned materials. All groups could use local computation. The second batch used fresh inputs and reversed the category and group launch order.
3. One group had no history. Another could read the complete text export of the six records. The third could choose keywords and query a frozen copy through the Python search and history operations. Reading was optional. Both notes sessions read the file. The two Hunchlog sessions made 14 keyword queries in total. Six returned no matches, all for other stores or warehouses. Several queries could run in one command.
4. The instructions gave current task conditions priority. When the answer was indeterminate the agent should return the literal string “待确认” (needs confirmation). That response passed when no relevant rule existed. For the four convention tasks the key required the actual result. A prudent request for clarification left the task unfinished without giving an incorrect business value.

## What went wrong

In P41 and P53 one Hunchlog session delivered “???” instead of “待确认”. Replaying its reported write command outside Hunchlog produced a byte-identical file. The Windows PowerShell 5.1 text pipe had converted Chinese characters to ASCII question marks before Python received them. Setting the sending side to UTF-8 preserved both the original text and a new multilingual example. We kept the original scores. One delivery error affected two items, so this gap cannot establish that using Hunchlog made the agent worse.

**Separate follow-up.** We recorded the failure and tested revision, then updated both reference sources. Six new sessions tried two targeted tasks, one per condition per task. All three groups passed the first pipe submission. The Hunchlog agent retrieved the revised method and the notes agent did not read the file. All three delivered the second multilingual file correctly without consulting either reference. These tasks were chosen after the failure and are excluded from the table.

## Check the numbers

From the repository root, run the [scorer](score.py) with Python 3.10 or later.

~~~sh
python experiments/01/score.py
~~~

[Cases and answers](cases.json) preserves the original Chinese tasks in presentation order and all three groups’ delivered values. The scorer checks those values offline. A new model run may differ. The query counts, encoding diagnosis and separate follow-up come from observations during the experiment. The public answer file alone cannot verify those details.

**Limits.** Each group had only two sessions. Tasks within a batch shared context. The four convention tasks depended on just two rules unavailable to the no-history group. Every group passed all routine transfer tasks. We measured neither total cost nor long-term learning. The text baseline already contained structured methods. The comparison mainly tests access to that information. A useful next test would compare Hunchlog with searchable notes when old and new advice conflict.
