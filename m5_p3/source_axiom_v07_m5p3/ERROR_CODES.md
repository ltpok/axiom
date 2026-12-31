# Axiom error codes (Phase 3, M6)

Every error is an `AxiomError` (schema errors of the JSON/compact frontends are its subclass `StructuredError`, codes unchanged).
`str(e)` is the human message and was not changed. `e.code` is the stable identifier to branch on. Location attributes, `None` when unknown:

- `node`: 0-based index into the graph's operations (JSON `nodes`, compact operations, `compile_nodes` nodes)
- `value`: value reference of that node (inputs are `0..N-1`, operation k is `N+k`; equals the compact reference)
- `offset`: character offset in text source (parser errors)

Text-frontend semantic errors (shape, dtype, rank) carry no location yet: the text parser keeps no source spans in its tree.

| Code | Raised by | Meaning |
|---|---|---|
| PARSE_ERROR | text parser | unexpected character/token, missing operand or `)`; has `offset` |
| NESTING_LIMIT | all compilers | expression deeper than the Python recursion limit allows |
| UNKNOWN_INPUT | compilers | name not among declared inputs |
| DTYPE_MISMATCH | compilers | operands of different dtypes (no implicit conversion) |
| MATMUL_RANK | compilers | matmul operand not rank 2 |
| SHAPE_CONTRADICTION | compilers | static equality of dimensions is false (e.g. matmul inner dims 3 vs 2) |
| INCOMPATIBLE_BROADCAST | compilers | two static dims that cannot broadcast (neither equal nor 1), at emission or after later equalities |
| INVALID_ARGUMENT | `Compiler.compile_nodes` | argument contract violated (names, node shape, references, output) |
| INVALID_TREE | `Compiler.compile_tree` | malformed nested-tuple node |
| INVALID_DIMENSION_NAME, INVALID_SHAPE, INVALID_DTYPE | `Dim`, `TensorSpec` | bad specification |
| MISSING_INPUT, INPUT_MISMATCH, DIMENSION_BINDING | runtimes | input absent, wrong type/rank/dtype/static size, or symbolic dim bound to two sizes |
| BROADCAST_GUARD_FAILED, EQUALITY_GUARD_FAILED | runtimes | runtime shape guard false |
| IR_SHAPE_MISMATCH | runtimes | computed array shape differs from IR (internal consistency check) |
| UNKNOWN_NODE, GRADIENT_DTYPE, SEED_REQUIRED, INVALID_SEED | Graph API | forward/gradient preconditions |
| NATIVE_UNSUPPORTED, NATIVE_CONTRADICTORY_GUARD, NATIVE_ABI_UNUSED_INPUT | C emitter | outside the static rank-2 float64 subset, contradictory guard, unused input in standalone ABI |
| StructuredError codes (INVALID_SOURCE, INVALID_JSON, DUPLICATE_KEY, INVALID_SCHEMA, INVALID_INPUTS, INPUT_MISMATCH, INVALID_NODES, INVALID_NODE, INVALID_REFERENCE, INVALID_OUTPUT, INVALID_COMPACT, TRAILING_DATA, NESTING_LIMIT) | JSON/compact frontends | schema/encoding validation, unchanged since v0.1 |

`AXIOM_ERROR` is the class default; no raise site in the package uses it (checked by test_phase3).
