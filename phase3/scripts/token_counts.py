"""M3: descriptive token counts of the three benchmark cases' program sources (text / JSON / compact), via
benchmark_v07 with tiktoken (approved install, tools/venv). No model call; counts source text only."""
import json, sys, benchmark_v07 as B, tiktoken
out = {'tiktoken_version': tiktoken.__version__, 'note': 'program source tokens only; OpenAI tokenizers; not model output/billed tokens', 'encodings': {}}
for enc in ('o200k_base', 'cl100k_base'):
    r = B.run(2, 0, enc)
    out['encodings'][enc] = {c: {k: {'bytes': v['source_bytes'], 'tokens': v['tokens'], 'status': v['tokens_status']} for k, v in r['cases'][c].items()} for c in r['cases']}
print(json.dumps(out, indent=1))
