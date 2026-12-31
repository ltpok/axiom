# Axiom Structured IR v0.1

Experimental JSON frontend sharing the existing compiler IR and C backend.
Inputs occupy indices 0..N-1 in JSON order. Each binary node adds one value;
references must point backward. Output may reference an input. Supported
ops: add, mul, matmul. Inputs must match compiler specs exactly. Duplicate
JSON keys and invalid references are rejected. Limits: 1,000,000 bytes
of UTF-8 source (str is measured after UTF-8 encoding; a str that cannot be
encoded, e.g. with a lone surrogate, is INVALID_SOURCE; same rule as compact) and 512 nodes. Unreachable valid nodes are not emitted. JSON ordering
is not canonicalized. Structured errors cover schema validation; semantic
compiler errors are AxiomError with a stable `code`, plus `node` (index into
`nodes`) and `value` (value reference) when the error comes from a node; see
ERROR_CODES.md. Lowering is by value index (Phase 2), recursive over operands.

Run `OPENBLAS_NUM_THREADS=1 python -m unittest -q` and
`OPENBLAS_NUM_THREADS=1 python benchmark_frontend.py`.
Benchmark measures Python frontend only, not AI tokens or native compilation.
