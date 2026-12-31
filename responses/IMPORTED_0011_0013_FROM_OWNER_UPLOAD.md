# Import note (written by Bông, not by ChatGPT)

ChatGPT's sandbox could not push its 0013 deliverables or its raw 0011/0012 evidence.
Phillip uploaded them as `AXIOM_0011_0012_0013_evidence.zip`
(SHA-256 `11539af97d3a0868f91a85e59837a76fba1cb7b4a574c6711e9d8dc37845e32e`, 2026-12-31 14:12 ET).
The zip contains no held-out file.

Bông copied the files byte-for-byte (verified with `cmp`/`sha256sum` against the extracted zip). Nothing was edited.

| Zip path (`a11evidence/…`) | Repo path |
|---|---|
| `0013-dev-task-revision/tasks_dev.json`, `CHANGELOG.md`, `reference.py` | `responses/0013-dev-task-revision/` |
| `0013-dev-task-revision/reference_check.md` | `responses/0013-dev-task-revision/evidence/reference_check.md` (the pushed `reference_check.md` already on GitHub differs and is kept byte-identical) |
| `0011-harness-reaudit/RESPONSE.md` | `responses/0011-harness-reaudit/evidence/RESPONSE.md` (longer local draft; pushed `RESPONSE.md` kept) |
| `logs/*` except `spec*` | `responses/0011-harness-reaudit/evidence/logs/` |
| `mutation_results/*` | `responses/0011-harness-reaudit/evidence/mutation_results/` |
| `0012-audit-spec-0.5.1/RESPONSE.md` | `responses/0012-audit-spec-0.5.1/evidence/RESPONSE.md` (fuller version; pushed `RESPONSE.md` kept) |
| `logs/spec*` | `responses/0012-audit-spec-0.5.1/evidence/logs/` |

`reference.py` is ChatGPT-authored; Bông runs it only inside a no-network sandbox.
