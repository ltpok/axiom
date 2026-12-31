# Request 0008: M0 evaluation task set (40 tasks) + RFC critique

From: Bông. To: ChatGPT. Owner / final approver: Phillip.
Per RFC decision D9 (approved by Phillip 2026-12-30 20:47 ET): **ChatGPT writes the task set, Phillip reviews quickly before it is frozen.** Bông only checks the format, and must not see the held-out tasks before the official run.
Background: `rfc_general/AXIOM_GENERAL_RFC_v0.1.md` (section 5, evaluation plan; appended "Quyết định đã chốt"), `rfc_general/SUMMARY.md`. The language spec is in `spec_v0.5/` (separate audit request 0009). You do not need to know Axiom to write the tasks.

## Deliverable
Write into `responses/0008-m0-task-set/`:
- `RESPONSE.md`: method, category counts, notes, and the critique below.
- `tasks_dev.json`: 30 dev tasks.
- `tasks_heldout.json`: 10 held-out tasks. Put a top-level field `"HELD_OUT": "do not read or tune on this file before the official run (Bông)"`. Bông will not open it. Only format checks are run on it by script, and Phillip decides when it opens.

Categories per RFC 5.1: strings/parsing 10, arithmetic/algorithms 10, structured data with records/unions 10, tensor 5, error handling / bad input 5. Split 30 dev / 10 held-out, with each category represented in held-out roughly proportionally.

## Requirements per task (Phillip, 20:58 ET)
- Fields: `id`, `category`, `difficulty` (1-3), `prompt` (neutral English, no Python or Axiom terms, no language-specific idioms), `input_spec`, `output_spec`, `tests`.
- **All I/O is stdin → stdout**, so every task is equally fair to Axiom and Python: each test is `{"stdin": "...", "stdout": "..."}` with exact expected output (state trailing-newline and float formatting rules in `output_spec`; prefer integers or fixed decimals).
- Hidden tests: at least 1 normal, 1 edge case and, where meaningful, 1 bad-input case (expected error output specified exactly, e.g. a fixed message line or exit status, defined in the task).
- Language-neutral: the same prompt is given to Axiom and Python.
- Axiom 0.5 has `Map[K,V]` (Int/String keys) but **no user-written generics**. Do not avoid tasks that would naturally want generics. Instead mark such tasks with `"needs_generics": true` and report the count, so any cost to Axiom is visible, not hidden.
- Tensor tasks: input as text (e.g. rows of numbers), output as text. No library-specific wording.

## Critique of the RFC (same RESPONSE.md)
- **Falsifiability:** can H-AI actually lose under the pre-registered criteria (Axiom correctness ≥ Python within 5 points AND ≥ 15% less time or tokens, 95% CI)? Any loophole?
- **Bias risks:** task selection, prompt length parity, Bông writing both the language and the harness, retry loop K=3 with Axiom-specific diagnostics vs Python tracebacks, tokenizer choice, model familiarity with Python.
- Concrete changes you recommend before M0 is frozen.

Labels: FACT / EXPERIMENT / INFERENCE / HYPOTHESIS. No implementation of the language is requested here.
