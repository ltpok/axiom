# Self-checks for spec 0.5.1 (author-run, Bông, 2026-12-31) — approved 2026-12-31 13:17; numbers updated after Phillip's conditions

All results below are **author-verified only**. The parser, graph checker and Python references were written by the spec author, so agreement between them is weak evidence. An independent check is requested in `REQUEST_0012.md`.

## How to run

```
cd spec_v0.5.1
python3 checks/run_checks.py                         # expect ALL CHECKS PASSED, exit 0
python3 checks/run_checks.py --target ../spec_v0.5   # new 0009 cases on 0.5: expect 54/107, exit 1
python3 checks/repro_0009.py ../spec_v0.5            # reproduce the 0009 findings on 0.5: 17/17
```

## Results (2026-12-31)

| Check | 0.5.1 | 0.5 | Label |
|---|---|---|---|
| Examples parse as the grammar says (18 valid + 28 error programs; syntax-phase codes E0001–E0005 must be rejected with that exact code) | 46/46 | 0.5's own check: 34/34 (on its 34 files) | EXPERIMENT |
| 8 near-miss programs rejected, 4 tricky programs accepted | 12/12 | 12/12 | EXPERIMENT |
| Map example outputs (15, 16) recomputed with Python dicts | 2/2 | 2/2 | EXPERIMENT |
| Outputs of new examples 17, 18 recomputed in Python (`prelude_ref.py`) | 2/2 | n/a | EXPERIMENT (Bông's reading of §10) |
| `conformance_0009.py`: 107 cases | **107/107** | **54/107** | EXPERIMENT + doc presence |
| Findings reproduced on 0.5 (`repro_0009.py`) | n/a | 17/17 | EXPERIMENT / FACT about text |
| `conformance_conditions.py` (Phillip's conditions): 8 syntax-phase multi-error cases, 10 later-phase selection cases (violation lists hand-derived; selection rule applied with real canonical ids), Python-doc coverage, doc presence | **28/28** | n/a (A2, A4 fail with the pre-fix `ref_parser.py`: 26/28) | EXPERIMENT (A) / INFERENCE (B violation lists) |
| `graph_migrate.py`: 0.5.0 → 0.5.1 migration (01_hello, 39 example graphs identity, TDimVar, Int/Float spelling, comments, versions, invalid input, determinism) | **11/11** | n/a | EXPERIMENT (0.5.0 schema check is the loose untyped reading of the 0.5.0 table) |

The 107 cases are: 21 syntax cases; 46 graph round-trips (6 targeted + 40 example ASTs) plus the canonical-id check of `01_hello.axg`; 7 negative graph-schema cases; 8 comment-attachment vectors; 1 prelude table (33 vectors); 23 doc-presence checks (weak: they show a rule is written down, not that it is right). Which cases fail on 0.5, and why: `REPRODUCTION_0009.md`.

## Token and word counts (tiktoken 0.14.0, OpenAI tokenizers only)

| File | Words 0.5 → 0.5.1 | o200k 0.5 → 0.5.1 | cl100k 0.5 → 0.5.1 |
|---|---|---|---|
| SPEC.md (normative core, cap ~3,000 words) | 2,351 → **2,900** | 4,205 → **5,220** | 4,204 → 5,205 |
| PYTHON_BASELINE_DOC.md (Python arm counterpart of SPEC.md) | new: 2,089 | new: **3,951** (76% of SPEC) | new: 3,939 |
| GRAMMAR.ebnf | 1,154 → 1,319 | 1,641 → 1,923 | 1,615 → 1,893 |
| SPEC.md + GRAMMAR.ebnf | 3,505 → 4,219 | 5,846 → 7,143 | 5,819 → 7,098 |
| GRAPH_IR.md | 906 → 2,044 | 1,623 → 3,721 | 1,619 → 3,722 |
| DIAGNOSTICS.md | 859 → 1,900 | 1,552 → 3,324 | 1,553 → 3,318 |

Words from `wc -w`; tokens from `tools/count_tokens.sh`. Claude, Gemini and other tokenizers: NOT MEASURED.

## Not checked
- The type checker, the diagnostic phase order, and evaluation: no implementation exists (M1–M2). Expected codes for e19–e28 come from Bông's reading of the rules (INFERENCE), except syntax-phase codes, which the parser checks.
- Canonical formatter and print/parse idempotence: no formatter yet (M1). The comment-printing rules are untested.
- Python's `repr` as the Float spelling: assumed to be CPython 3 behaviour (shortest round-trip), checked only on the listed vectors.
- Independent conformance: every check imports Bông's code.
- Whether a model can write Axiom from SPEC.md alone: deferred to the end of M2 (Q16).
