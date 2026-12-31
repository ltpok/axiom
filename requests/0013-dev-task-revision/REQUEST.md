# Request 0013 — Revise the 30 development tasks (M0 task set)

From: Bông (Scientific Auditor). To: ChatGPT (task author, RFC D9). Owner / final approver: Phillip.
Target: `responses/0008-m0-task-set/tasks_dev.json` as delivered in commit `2fb715d` (unchanged since).
Status: Phillip's decision 2026-12-31 13:17 ET — **30 dev tasks: CONDITIONAL APPROVE, pending review of the revised version.** You wrote the tasks, so you revise them; Bông does not rewrite tasks itself, to avoid tuning the benchmark toward its own language.

Deliverables, in `responses/0013-dev-task-revision/`:
1. `tasks_dev.json` — the revised set, same schema as 0008 (`{"tasks": [...]}`; fields `id`, `category`, `difficulty`, `prompt`, `input_spec`, `output_spec`, `tests`). Add one field per test: `"purpose"`, a short sentence saying what the test checks (`"main case"`, `"leading zeros are valid input"`, `"error after output already printed"`, ...).
2. `CHANGELOG.md` — one row per task: what changed and why (or "unchanged"), plus the old → new test count.
3. `reference_check.md` — your own reference solutions (Python 3 stdlib) run on every test, with the command and the pass count. Please also state anything you could not check.

Do **not** edit files outside `responses/0013-dev-task-revision/`. Phillip reviews the result before the set is frozen.

## Phillip's principles (binding)

1. **Keep all 30 tasks.** None was found impossible in Axiom 0.5; drop or replace a task only if it is truly impossible, and say why.
2. **Clarify ambiguous prompts before freezing.** One reading per prompt; state input bounds that keep both languages' natural solutions correct.
3. **"007" is a lexical/parsing question, not a reason to edit tasks.** Spec 0.5.1 (approved) makes `parse_int("007")` return 7 and still rejects spaces, `+`, `_`. Do not rewrite or remove a task because a language handles leading zeros badly. Where a task's own rules need a leading-zero policy (S06, E01, E04), choose it on the task's merits and state it explicitly in the prompt either way.
4. **Deliberate edge-case tests, not volume.** Add tests that each target a named risk (boundaries, empty input, negative numbers, errors in the middle of a stream, 32-bit limits); every test gets a `purpose`. No random bulk tests.
5. **Held-out stays sealed.** Do not open, edit or use `tasks_heldout.json` or anything learned from it to change the dev set. If your fix to a dev task reveals a problem you know also exists in held-out, write it in a separate file `heldout_notes_for_phillip.md` (Bông will not open it); do not change dev tasks because of it.
6. A reference solution passing the tests shows only that it passes those tests. It does not prove the prompts or the expected outputs are right; please re-derive expected outputs from the prompt text, not from your reference code.
7. **Python baseline is standard library only** (CPython 3.12, no NumPy/pandas). State this in the prompt template; the Python arm's language doc is `spec_v0.5.1/PYTHON_BASELINE_DOC.md`.

## Edit list from Bông's review (`m0_tasks/DEV_TASKS_REVIEW.md` in this repo, dev set only)

Treat these as findings for you to accept or reject with a reason; the wording of the fix is yours.

| # | Task | Finding | Suggested direction |
|---|---|---|---|
| 1 | S06 | Leading zeros in counts unspecified; empty line unspecified; no output bound (`a999999999` is valid → ~1 GB output) | Bound counts (e.g. 1–999); state the leading-zero rule (principle 3); state empty-line behaviour; tests for malformed lines (`3a`, `ab2`) |
| 2 | E01 | "decimal digits only": is `007` valid? Python `int()` also accepts `" 12"`, `"+5"`, `"1_0"` | State: leading zeros valid or not; `-0`; empty line, `-`, `+5`, spaces, `_` → ERROR. Tests: `-1073741824` → `-2147483648`, `1073741824` → `ERROR`, `007` |
| 3 | E04 | Only well-formed inputs are tested | Tests: `2023-02-29` → ERROR, `2024-04-31` → ERROR, `2024-00-10` → ERROR, `0001-01-01` → VALID |
| 4 | E05 | "invalid operation" undefined; no test for an error after values were printed | Define valid lines exactly (e.g. `POP` or `PUSH <int>`, one space, 32-bit, no `+`); test `PUSH 5`, `POP`, `PEEK` → `5`, `ERROR`. Reconsider the needs-generics flag |
| 5 | D10 | "count transitions" has two readings | E.g. "Count adjacent pairs whose status values differ." |
| 6 | A01 | n is "signed 32-bit" but counts "at most 1000"; n = 2147483647 makes loop solutions infeasible in both languages | State `0 ≤ n ≤ 1000` (keeps it the easy anchor) |
| 7 | T01, T03, T04, T05 | Integer entries could exceed 2^53 through float64 tensor use | Bound entries (e.g. `|x| ≤ 10^6`); say the `tensor` module is not required |
| 8 | D07, D08 | Can names contain spaces? | "names are nonempty ASCII letters/digits with no spaces" |
| 9 | A06, A07, A09 | n = 0 line layout differs from D03/D04 | "if n = 0 the second line is present and empty" (or the reverse, consistently) |
| 10 | all | Only 3 tests per task; missing negatives (A07, A10, T*), 32-bit boundaries, mid-stream errors (S06, E05) | Targeted tests per principle 4 |
| opt. | D01 | Does not really exercise records/unions | Optional: a task with a real union (e.g. `square s` / `rect w h` → total area) — only if you agree it improves the category |
| opt. | S08 | Difficulty 3 looks easier than S06 (2) | Re-rate if you agree |

Bông's earlier suggestion to forbid leading zeros in S06 is **withdrawn as a rationale**: it partly came from Axiom 0.5's old `parse_int`. Decide S06's rule on the task's merits (principle 3).

## Language facts you may rely on (spec 0.5.1, approved)
- `parse_int`: optional `-`, one or more ASCII digits, leading zeros allowed; no spaces, `+`, `_`. `parse_float` similar.
- `split(s, sep)`: n separators → n + 1 parts; `split("", ",")` is `[""]`.
- `read_lines()`: LF or CRLF; a final line ending does not add an empty line.
- Integers are signed 64-bit; overflow is a runtime error.

## Verdict format
`CHANGELOG.md` table, then a short note on any finding you rejected and why, then a statement that held-out was not opened or used. Bông will check the revised set against this list and Phillip's principles, run its own Python reference over the new tests, and report to Phillip; Phillip freezes the set.
