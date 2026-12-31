# Compact Structured Encoding v0.1

Inputs are externally declared in insertion order. `M`=matmul, `A`=add, `P`=elementwise multiply, `O`=explicit output. Each operation appends one reference. `M01 A32` means `(x @ w)+b` for inputs x,w,b. Output defaults to the last operation. References 0–9 use one digit, 10 and higher use `{10}`, `{11}`, etc. Whitespace is optional. Empty programs, forward references, invalid opcodes, trailing data after output and over 512 nodes are rejected. Explicit output may select an earlier value. The canonical compiler eliminates unreachable nodes, so canonical instruction IDs can differ from source reference IDs.

All frontends use the same typed IR and native C emitter. Compact lowering validates the postfix program and lowers its nodes by value index through the compiler's node path (`Compiler._compile_nodes`, shared with the JSON frontend); it neither serializes through JSON nor builds a nested tree. Source that is not encodable as UTF-8 (for example a lone surrogate) is rejected with `INVALID_SOURCE`; the size limit counts UTF-8 bytes. This isolates the new encoding without changing backend semantics. Native backend remains limited to static rank-2 float64 and supported operations; standalone ABI requires all declared inputs to be used.

## Benchmark

`python benchmark_v07.py --encoding o200k_base` runs 3 fixed cases, checks IR parity, measures source bytes, frontend, C compiler only, and end-to-end frontend-to-executable with cc -O2. It uses real tiktoken when installed; no byte/character proxy for token count. 1000 frontend iterations and 15 native iterations by default. Native timings are noisy and should not be treated as significant differences.

`python benchmark_ai.py --prompts` exports the 9 task/format prompts. Capture responses from the same model with identical generation settings and balanced repeated trials. Save JSONL with fields `case`, `format`, `trial`, `attempt`, `model`, `source`, `generation_ms`. Run `python benchmark_ai.py responses.jsonl`. It compiles to native executable and checks numeric output against independent NumPy expressions. The measured verified time is cumulative recorded generation plus actual local verification through first correct result. No AI inference latency is available without a model runner or recorded responses. Prompt token accounting and network latency are not included.

## Current findings

See `benchmark_v07_results.json`. Compact wins on source bytes and frontend median for all three small cases in this environment. End-to-end differences are dominated by C compilation and are not established as meaningful. Real tokenizer counts and AI generation benchmark are unavailable in this environment; tiktoken installation failed due to DNS/network access. This does not establish AI superiority.
