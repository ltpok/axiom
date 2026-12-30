# Axiom AI-Native RFC 001 — Minimize time to verified executable

Status: research proposal, not an implementation or performance claim.

## Objective
Minimize wall-clock time and compute cost from task specification to a verified executable. Optimize generation, compilation, repair, and runtime jointly. No claim of universal superiority without measurements.

## Existing baseline
The current Python compiler produces a typed tensor instruction sequence with input, add, mul, and matmul. The experimental native backend uses C as an intermediate. Preserve this working path as a reference; direct machine code is a separate milestone.

## Core design
1. Keep human-readable Axiom syntax and add a structured operation graph input that lowers to the same canonical IR.
2. The graph must explicitly identify inputs, operations, operand references, output IDs, dtype and shape contracts. Reject cycles, missing operands and ambiguous outputs before lowering.
3. Do not require redundant inferred types or shapes. Explicit contracts are mandatory at module boundaries; internal types may be inferred.
4. Canonicalize graphs before caching: deterministic topological ordering, stable operation serialization, versioned compiler and target settings. Preserve operand order for noncommutative operations.
5. Cache keys include canonical IR, compiler version, target architecture, optimization mode, ABI, and dependency hashes. Cache only deterministic artifacts.
6. Provide machine-readable diagnostics with stable codes, location/node ID, expected/actual values, and suggested repair only when sound.
7. Use a fast build mode and an optimized release mode. Both preserve observable semantics; do not silently change floating point rules.
8. Permit independent module generation and compilation in parallel when contracts are known. Do not assume parallel model inference is available.
9. Human-readable and graph forms must round-trip at the semantic level, not necessarily at the formatting level.
10. Avoid arbitrary macro systems and hidden implicit conversions in the initial language core.

## First experiment
Compare text input and structured graph input for the same supported tensor expressions. Keep model, hardware, prompt budget, compiler version and task set fixed. Report token count per tokenizer, generation time, valid-first-attempt rate, parse/validation time, lowering time, native code generation time, repair iterations, total time to verified result, and runtime. Include invalid cases and a held-out task set. Do not use a single benchmark as proof of general superiority.

## Acceptance criteria
- Existing text programs retain semantics.
- Structured graphs lower to equivalent canonical IR.
- Malformed graphs return deterministic structured errors.
- No benchmark claim without reproducible commands, environment, raw measurements and correctness checks.
- Measure warm and cold builds separately.

## Non-goals for RFC 001
No claim that graph output is inherently faster than text. No production compiler, GPU backend, self-hosting compiler, or formal verification claim. No compressed token vocabulary until tokenizer-specific experiments justify it.

## Next implementation slice
Add a versioned JSON graph loader for input/add/mul/matmul and a verifier. Then test equivalence against the existing compiler on valid and invalid graphs. JSON is a transparent baseline, not the final AI representation.
