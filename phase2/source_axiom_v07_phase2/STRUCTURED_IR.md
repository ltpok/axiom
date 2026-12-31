# Axiom Structured IR v0.1

Experimental JSON frontend sharing the existing compiler IR and C backend.
Inputs occupy indices 0..N-1 in JSON order. Each binary node adds one value;
references must point backward. Output may reference an input. Supported
ops: add, mul, matmul. Inputs must match compiler specs exactly. Duplicate
JSON keys and invalid references are rejected. Limits: 1,000,000 source
units and 512 nodes. Unreachable valid nodes are not emitted. JSON ordering
is not canonicalized. Structured errors cover schema validation; semantic
compiler errors still use AxiomError. Existing recursive lowering remains.

Run `OPENBLAS_NUM_THREADS=1 python -m unittest -q` and
`OPENBLAS_NUM_THREADS=1 python benchmark_frontend.py`.
Benchmark measures Python frontend only, not AI tokens or native compilation.
