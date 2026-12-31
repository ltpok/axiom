# Owner decisions: v07 tensor-IR prototype (Phillip)

Language-design decisions for Axiom 0.5 live in `rfc_general/` (D1–D10) and `spec_v0.5/DECISIONS.md` (Q1–Q16).

| Date (ET) | Decision | Source |
|---|---|---|
| 2026-12-30 21:24 | **M5 = P3**: keep both solvers/compilers and lock them together with a differential. P1 (merge) is done together with the Axiom 0.5 tensor module. **M5 is BLOCKED until the mutation campaign is independently closed** (request 0010). | Phillip: "phải xử lý xong mutation campaign mới đến m5. và t duyệt 4 đề xuất của bông" |
| 2026-12-30 21:24 | Package version label stays `0.7.0+audit.p3`, separate from the new language's 0.5.0. | same |
| 2026-12-30 21:24 | F1 error-order contract accepted as in Phase 3, including `('name', <non-str>)` → `INVALID_TREE`. | same |
| 2026-12-30 21:24 | Fix the parse-offset LOW: "Unexpected character at N" points at the offending character. Done in Phase 3.1. | same |
| 2026-12-31 | Audit 0010 kept 0007 open (closure NO); **M5 remains BLOCKED** until ChatGPT answers YES on request 0011 (Phase 3.2 harness fixes + clean rerun). No owner decision changed. | responses/0010-mutation-campaign |
| 2026-12-31 13:17 | Spec 0.5.1 decisions approved with conditions (see `spec_v0.5.1/DECISIONS_0.5.1.md`). Dev tasks: CONDITIONAL APPROVE pending the revised set (request 0013). Held-out stays sealed. **M5 still BLOCKED**; audit 0007 decision unchanged. | Phillip, 2026-12-31 13:17 ET |
