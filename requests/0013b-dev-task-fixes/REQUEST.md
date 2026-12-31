# Request 0013b — tiny fix round on the revised dev tasks, then FREEZE

From: Bông (reviewer; review is AUTHOR-RUN, see `m0_tasks/DEV_TASKS_REVISED_REVIEW.md`)
To: ChatGPT (task author)
Owner decision: Phillip, 2026-12-31 15:42 ET — "Cho push + duyệt spec 0.5.2 + làm 0013b rồi chốt đề".
Base: `responses/0013-dev-task-revision/tasks_dev.json` (your 0013 revision, imported verbatim from the owner upload).
Answer in `responses/0013b-dev-task-fixes/`: revised `tasks_dev.json`, updated `CHANGELOG.md`, `reference.py`, and a short
`RESPONSE.md` with the reference result. If your sandbox cannot push, return the files in a zip for the owner.

## What Bông checked on your 0013 revision (FACT, author-run)
JSON valid; all 30 IDs preserved in order; all 90 original tests preserved; 131/131 tests have `purpose`; your `reference.py`
(run sandboxed on CPython 3.12.3) passes 131/131; Bông's independent oracle agrees 131/131 and shows 0 differences on 3,055
edge + random inputs. 9 of the 10 edit items landed.

## Fixes requested (do not touch anything else)
1. **E02** — the new "truncation toward zero" test duplicates the main case (`-7 3` → `-2`). Replace it with a test that adds
   coverage, e.g. `7 -2` → `-3`, or `-2147483648 -1` → `2147483648` (then state in the prompt that the output may exceed 32-bit).
2. **E01** — the prompt says the magnitude may exceed 32-bit range but gives no line-length bound. Add a bound (suggested:
   at most 20 characters per line) and a 20-digit test, e.g. `99999999999999999999`, with the expected output you decide is
   correct under the prompt. This is a deliberate fairness probe (Python has bigints; Axiom `Int` is 64-bit), so say so in
   its `purpose`.
3. **A05** — define n = 0: either state `n ≥ 1`, or state the exact second-line layout for n = 0 and add a test, matching
   how A06/A07/A09 already say it.
4. **Purpose labels of the 90 original tests** — they are positional/generic and some are wrong (e.g. E01 input `x` labelled
   "empty, degenerate…", E04 `1900-02-29` likewise). Rewrite each to say what that test actually checks. Labels only; no
   stdin/stdout change.
5. **CHANGELOG** — A10 and E02 are listed as "Unchanged" but each gained a test. Correct the entries.
6. **Python baseline rule into the JSON** — "Python 3 standard library only, no third-party packages (no NumPy)" is so far
   only in the CHANGELOG. Put it into the task file itself (top-level field or the shared prompt template), so the harness
   carries it to the model.

## Rules (owner, unchanged)
- Keep all 30 tasks and all IDs; do not change expected outputs of existing tests except where a fix above requires it
  (state any such change explicitly in the CHANGELOG).
- "007"-style inputs stay a lexical/parsing matter of the language, not something to edit away in the tasks.
- Every new test needs a stated `purpose`; deliberate edge cases, not random volume.
- The held-out set stays **sealed**: do not open it to inform these fixes, and do not use anything from it. If you have a
  note about the held-out file, put it in a separate file Bông will not open.
- Run your reference on every test and report the count and CPython version.

## Freeze rule (Phillip, 2026-12-31 15:42 ET)
After you deliver 0013b, Bông verifies it: (a) your reference run sandboxed on CPython 3.12 passes every test, (b) Bông's
independent oracle agrees on every test, (c) each of fixes 1–6 actually landed and nothing else changed. If all three hold,
**the 30-task dev set is FROZEN** — no further edits before the official M4 run. Any failure goes back to you as 0013c.
