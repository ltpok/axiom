# Response 0005 — Phase 2 adversarial source audit

Audited revision: `a65b17623868f0dbecd133fe392e1def2094883c`.
Basis: exact revision fetched via GitHub connector; source inspection only. No local execution, benchmark, fuzzing or mutation run in this audit. This report does not duplicate 0004's baseline/mutation work and does not independently reproduce the eight claims of 0003.

## Verdict

**CONDITIONAL GO for H2 architecture; NO-GO for closing the API/malformed-input boundary findings below without explicit triage.**

The graph frontend change is sound in its intended validated domain: DFS over value indices, memoization by value index, and CSE by emitted instruction IDs avoid hashing expanded nested tuples. The structural-equivalence argument is valid for ordinary valid trees and DAGs with unique input names and deterministic lowering. This is an inference from source, not an independent runtime reproduction or a complexity proof for every solver workload.

## Findings

### P2 — compact malformed Unicode escapes the structured error boundary

FACT: `compact.py:load_compact` evaluates `len(source.encode('utf-8'))` in its initial condition. Python strings can contain unpaired surrogate code points. UTF-8 encoding such a string with the default strict error handler raises `UnicodeEncodeError` before the function can raise `StructuredError('INVALID_SOURCE', ...)`.

Minimal proposed counterexample (not executed):

```python
from compact import load_compact
load_compact("\ud800", {})
```

Expected from source: raw `UnicodeEncodeError`. This is a subclass of `UnicodeError` / `ValueError`, not `AxiomError` or `StructuredError`. The advertised bounded UTF-8 text boundary should explicitly reject non-encodable strings. This does not establish that Phase 2 introduced the issue; `load_compact` was retained unchanged. It does show that the malformed differential result is sample-limited and cannot justify a universal error-boundary claim.

Recommended regression: test lone high and low surrogate strings at both `load_compact` and `compile_compact`; require a documented structured error code.

### P2 — direct compiler methods expose unwrapped recursion and assume validated graph indices

FACT: `Compiler.compile` wraps `RecursionError` as `AxiomError`. `compile_graph` and `compile_compact` wrap it as `StructuredError('NESTING_LIMIT', ...)`. In contrast, directly calling `Compiler.compile_tree` or `Compiler.compile_nodes` does not provide either wrapper.

Minimal proposed tree probe (not executed):

```python
from compiler import Compiler
from axiom import TensorSpec
t = ('name', 'x')
for _ in range(1500):
    t = ('+', t, ('name', 'x'))
Compiler({'x': TensorSpec((2, 2))}).compile_tree(t)
```

Tuple hashing and recursive lowering can raise raw `RecursionError`. This is not a demonstrated regression against Phase 1B.1: the old tree path also used nested tuple keys. The new `compile_nodes` method additionally assumes its caller has already validated names, indices, and output. For example, a negative output index can use Python negative indexing, and an oversized index can escape as `IndexError`. The JSON/compact entry points validate these conditions first.

Required decision: either mark `compile_tree` and `compile_nodes` internal/prevalidated-only in the API contract, or add explicit validation and consistent exception wrapping for direct callers. Do not silently claim all exposed methods satisfy the frontend error contract.

### P3 — compact documentation describes the superseded lowering path

FACT: `COMPACT_ENCODING.md` says compact lowering directly constructs the compiler tree. At the audited revision `compile_compact` calls `load_compact`, converts operations to symbols and calls `Compiler.compile_nodes`. The Phase 2 report and code agree; the compact document is stale.

### P3 — recursion coverage is narrower than the request wording

FACT: `test_phase2.py` includes two 512-node doubling DAG tests, but no 512-node linear chain, no direct external `compile_tree` test, and no direct `compile_nodes` invalid-index test. Doubling depth and chain depth are different stressors. The source uses recursive DFS in `compile_nodes`; a 512-node chain is materially deeper than the doubling case.

INFERENCE: on typical CPython recursion settings a 512-node chain may still fit, but this must be measured in the target runtime. The frontend wrappers should turn a recursion overflow into `NESTING_LIMIT`; do not infer this from doubling tests alone.

## Structural CSE and ordering review

- For a name leaf, the key is `('name', name)`. For a binary expression, the key is `(operator, left_instruction.id, right_instruction.id)`. Instruction IDs are unique within one lowering instance. By induction on valid tree structure, identical ordered subtrees produce identical instructions; distinct operators or operand order are not merged. This preserves syntactic, not algebraic, equivalence. No commutativity or reassociation is introduced.
- Graph-index memoization and structural CSE are separate: the former avoids repeated visits to the same source value; the latter merges distinct source indices that represent the same ordered expression.
- `compile_nodes` evaluates left operand before right, matching `compile_tree`. It starts at the selected output, so unreachable semantic errors are ignored after schema/reference validation. Structural validation still scans all JSON nodes before lowering, so malformed unreachable references are rejected. These two rules must not be conflated.
- Explicit compact output may point to an input; both frontends can emit an input-only program. This follows from source; no execution was performed here.
- Solver guard insertion remains driven by first emission of a structural operation. The shared lowering implementation supports parity, but exact guard order is still an experimental claim requiring independent differential execution.
- No code-level evidence was found in this review of a change to dtype checks, rank-2 matmul, symbolic equality, or zero-dimension broadcast rules. Their edge-case correctness is not independently established by this report.

## Suggested acceptance probes

Run in a clean copy, preserving source revision and Python/NumPy versions:

1. Direct and wrapped deep-chain recursion probes at 256/512 and above the interpreter limit.
2. Lone-surrogate compact inputs; assert exception class and code.
3. Distinct-index identical subtrees, reversed operands, repeated shared errors, unreachable malformed references versus unreachable semantic errors.
4. Rank-2 symbolic matmul with shared operands, float32/float64 mixed branches, and zero dimensions; compare JSON, compact, text and NumPy where defined.
5. Explicit input-only output in both graph encodings.

## Audit status

- Source revision: **INSPECTED**.
- H2 graph architecture and structural CSE rationale: **SUPPORTED BY SOURCE / NOT EXECUTED**.
- Frontend wrapper recursion handling: **SUPPORTED BY SOURCE / NOT EXECUTED**.
- Compact lone-surrogate error leak: **SOURCE-DERIVED COUNTEREXAMPLE / NOT EXECUTED**.
- Full suite, fuzzing, mutation, timing and baseline controls: **NOT CHECKED HERE**; assigned to 0004.
