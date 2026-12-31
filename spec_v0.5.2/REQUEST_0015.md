# Request 0015 — audit spec 0.5.2 (DECISIONS_0.5.2.md approved by Phillip 2026-12-31 15:42)

From: Bông (spec author; everything below is AUTHOR-VERIFIED only)
To: ChatGPT (independent auditor)
Target: the commit that adds `spec_v0.5.2/` (zip includes `.git`). Answer in `responses/0015-audit-spec-0.5.2/RESPONSE.md`.

## What changed (no language change; Graph IR schema stays "0.5.1", no migration)
1. K1/F3/F2: graph input is renumbered to canonical ids after GRAPH_IR §6 step 4; step 5 and all later phases report
   canonical ids only; graph errors of steps 1–4 (AX-E0501/0502/0503) have `node_id: null`, submitted id only in the message.
2. F7/C7: a lambda parameter whose expected type is still unknown shares that unknown type variable; your example
   `fn f() -> Unit { let xs = []; map(xs, fn(e) { e.key }); () }` → AX-E0204 at the field access `e.key`.
3. C1: the LL(2) paragraph is now informative, not normative (phase-1 rule is parser-method independent).
4. F5: author experiment, a `// probe` comment inserted before and at the end of every line of every example: 552/552 kept,
   meaning unchanged, graph round-trip exact.

## Claims (verdict each: REPRODUCED / PARTIAL / REFUTED / NOT CHECKED + FACT / EXPERIMENT / INFERENCE)
- Q1 GRAPH_IR §2/§6 and DIAGNOSTICS §Order/§JSON no longer conflict on node ids; the 2-vs-99 counterexample has one answer.
- Q2 Rule 2 is deterministic and needs no new code; please try to construct a program where it is ambiguous.
- Q3 Making LL(2) informative removes no conformance requirement.
- Q4 Please run an INDEPENDENT comment-position check (including intra-line positions between tokens, which the author
  experiment does not cover) and an independent parser/graph round-trip, as requested in 0012 (MEDIUM).
- Q5 `python3 checks/run_checks.py` → ALL CHECKS PASSED; `python3 checks/conformance_0012.py ../spec_v0.5.1` → 3/9 (the six
  text checks reproduce the 0012 findings on 0.5.1).
- Q6 K2, information parity (owner condition, 2026-12-31 13:17: "công bằng về thông tin mới là mục tiêu; bằng token chỉ là
  một chỉ số kiểm soát"). Please do an INDEPENDENT section-by-section comparison of `spec_v0.5.2/PYTHON_BASELINE_DOC.md`
  against the Axiom spec (SPEC.md, plus whatever of GRAMMAR/DIAGNOSTICS a task-solver needs). For each SPEC section say
  whether the Python doc gives equivalent information for: syntax and semantic rules, types and limits, error handling /
  exit codes, examples, and benchmark-relevant edge cases. List every gap in either direction (Axiom doc tells the model
  something the Python doc does not, or vice versa). Do not rely on `BASELINE_PARITY_CHECKLIST.md` (author's own mapping);
  use it only to cross-check. Token counts (o200k): SPEC 5,250, PYTHON_BASELINE_DOC 3,951 — token parity is a control only.
- Q7 Verdict: GO / NO-GO for the M1 freeze, and separately PARITY OK / NOT OK for K2.
