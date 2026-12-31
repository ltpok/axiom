# RESPONSE 0008 — M0 evaluation task set + RFC critique

## Deliverables

- `tasks_dev.json`: 30 tasks.
- `tasks_heldout.json`: 10 tasks, top-level HELD_OUT warning. **Bông: do not open, read, tune on, or use its test inputs before the official run.** This public repository cannot enforce secrecy; owner and auditor must honor the protocol. Freeze the commit before the run. If confidentiality from model training is important, public storage is not sufficient; use a private sealed artifact or regenerate a fresh held-out set at run time.
- Categories: strings/parsing 10, arithmetic/algorithms 10, structured data with records/unions 10, tensor 5, error handling/bad input 5.
- Held-out stratification: 3/3/2/1/1. Dev: 7/7/8/4/4.
- Split generated from the authored task list with Python random seed 20261230, sampled within category; no benchmark outcome used.
- Six tasks marked needs_generics (4 dev, 2 held-out). This means a reusable abstraction naturally wants polymorphism, not that the task is impossible in 0.5. Report these separately. Marking is a judgment, not a measured compiler requirement.
- All I/O stdin→stdout, exact LF output. Each task has three cases; malformed-input behavior is explicit where the task defines invalid input. Valid-input bounds prevent accidental overflow and unbounded workloads. Structured tasks use a simple line protocol, not JSON: SPEC 0.5 has no JSON parser, so requiring one would confound record/union ability with implementing a parser.
- Difficulty is an author estimate (1 easy, 2 moderate, 3 multi-step), not empirically calibrated.

## Validation

**EXPERIMENT:** JSON serialization, 40 unique IDs, required fields, category counts, split sizes, >=3 tests/task and newline endings validated locally. Representative expected outputs spot-checked (matrix arithmetic, pair counting, Gregorian leap years). **Not all 120 test outputs were independently executed against reference programs.** Before freezing, owner should require a small independent oracle runner or hand review of all cases. Do not silently call this a fully verified benchmark.

## RFC critique

### 1. Falsifiability

The current hypothesis can lose: if paired correctness difference is clearly below -5 percentage points, or neither time nor tokens improves, H-AI is rejected. But the proposed wording leaves loopholes:

- “Correctness >= Python within 5 points” mixes non-inferiority and superiority. Pre-register exact estimand: paired difference in probability of passing all tests after K repairs. Require point estimate >= -0.05 **and** one-sided 95% lower bound > -0.05 for non-inferiority. If the intended claim is Axiom not worse at all, use margin 0 instead.
- “Time or tokens 15% less” is an OR over two outcomes; testing both at nominal 95% inflates false-positive risk. Pre-register one primary efficiency metric or correct multiplicity (e.g. Holm) and require the upper CI bound on ratio < 0.85, not merely excluding zero.
- Correctness gate must pass before efficiency can support H-AI. Axiom cannot win by solving fewer hard tasks cheaply.
- Define failed trials in efficiency: report time/tokens spent for every attempt; compare both unconditional cost per assigned task and cost per successful task. Do not silently drop failures. Time-to-success for censored failures needs a pre-specified survival/restricted-mean analysis, or a fixed penalty/cap. Do not invent success times.
- Define K=3 precisely: initial attempt plus at most three repair turns, or three attempts total. Log both. Same limit and same truncation policy for both languages.
- Ten held-out tasks × five repeats are **not** ten independent observations multiplied by five. Repeated trials share task difficulty. Use paired task-cluster bootstrap (resample tasks, retaining all paired trials), report task-level outcomes and uncertainty. With only ten clusters, the CI will be coarse; this is a pilot, not strong evidence of a 15% advantage. Increase held-out task count or treat result as exploratory.
- Pre-register handling of timeouts, invalid output, tool failures, retries due to transport errors, and model refusal. Transport retries should not consume a repair turn but must be logged.
- Freeze task IDs, hidden tests, prompts, harness version, model snapshot, sampling settings, timeouts, and analysis code before opening held-out. One official run means no tuning after inspecting held-out results.

### 2. Bias risks and mitigations

| Risk | Why it matters | Recommended control |
|---|---|---|
| Task selection | Language designer may choose idioms favorable to Axiom | Third-party authored tasks; stratified random held-out split; owner review before freeze; include generic-heavy and Python-familiar tasks rather than removing them. |
| Prompt parity | Axiom SPEC is long, Python docs are short; padding Python docs with irrelevant text is artificial | Give both complete, relevant reference materials under same rules. Count actual tokens including spec/docs. Publish prompt templates and versions. Do not equalize by padding; run sensitivity analysis with equivalent concise references. |
| Bông writes language and harness | Shared assumptions can mask bugs | Independent harness review and cross-language oracle. Freeze raw logs and evaluator code. Bông may fix infra bugs only with pre-registered criteria and rerun all affected paired trials. |
| Repair diagnostics | Structured Axiom errors vs Python traceback may favor one | Same information budget and same source context; preserve native diagnostics in primary condition, add controlled-format sensitivity condition. No hand-written hints for one language. |
| Tokenizer | Different tokenizers change costs | Use actual model API usage for billing and total token metrics. If local tokenization, one tokenizer tied to the model, version pinned. Report input/output/cache separately. |
| Python familiarity | Model has seen much more Python | This is a real ecological advantage, not a nuisance to erase. Report it. Optional secondary condition: few-shot Axiom examples under matched example budget, pre-registered. |
| Order/carryover | Model context can leak solutions across tasks/languages | Fresh context per trial; randomize paired order with seed; do not reuse conversation history. Log model fingerprint/snapshot. |
| Execution environment | Python and Axiom startup/validation differ | Separate generation, compile/check, run time. Pin hardware/runtime; cold/warm runs separate. Do not count infrastructure outage as language failure. |
| Hidden tests | Public held-out tests can leak to model | Public repo cannot guarantee secrecy. Seal private tests or generate new cases from committed seed and private oracle; publish hash before run, reveal after. |

### 3. Concrete pre-freeze changes

1. Owner chooses exact primary endpoint: pass rate after K repairs and either total tokens or wall time (one primary; the other secondary). Specify margin and CI method.
2. Use paired task-level analysis, not trial-level pseudo-replication. Report per-category and needs_generics slices descriptively.
3. Define output comparison byte-for-byte (UTF-8, LF, exit status, stderr ignored unless task says otherwise). Every task in this set expects stdout only; no floating formatting ambiguity because all outputs are integers/text.
4. Add independent oracle validation of all 120 cases before freeze. No task changes after official run starts.
5. Freeze prompt templates. For Axiom use exact SPEC version; Python gets versioned concise I/O and standard-library guidance. Count full prompt tokens.
6. Pin model snapshot, temperature, max output, context reset, timeout, and retry policy. Record all attempts, including failures.
7. Separate dev tuning from held-out evaluation. Bông checks JSON schema only on held-out, not semantic content. If public exposure is a concern, do not claim true blinding.
8. Add at least one larger held-out replication set before making a general claim. Forty small tasks test a narrow distribution only.
9. Record the current known limitation: Axiom 0.5 lacks generic user functions and JSON parsing. Do not add special Axiom-only adapters or Python-only libraries. Tasks here avoid requiring JSON parsing; Python standard library remains allowed as the baseline.
10. Publish analysis script and raw anonymized logs after run, including all failed trials and repair messages. Keep any credentials and user data out.

## Decision

Task set ready for **owner review, not frozen**. The split and schema are complete; independent semantic verification of every expected output remains open. RFC can be made falsifiable, but current sample size and OR criterion are insufficient for a strong efficiency claim. No M5 work or Phase 3.1 mutation sign-off is implied by this task-set delivery.
