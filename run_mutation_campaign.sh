#!/bin/sh
# Axiom mutation campaign (Phase 3.1). Needs python3 + numpy only. Details: phase3_1/mutation/README.md
# Usage:
#   sh run_mutation_campaign.sh plan N          # shard plan for N shards (estimated seconds per shard)
#   sh run_mutation_campaign.sh shard I N       # run shard I of N (1-based)
#   sh run_mutation_campaign.sh only ID[,ID]    # run selected mutants (ID or set:ID)
#   sh run_mutation_campaign.sh merge           # merge all shard results in audit_out/mutation and check coverage
#   sh run_mutation_campaign.sh survivors       # standalone equivalence / non-equivalence evidence for survivors
#   sh run_mutation_campaign.sh all             # everything in one go (~10 min on 1.5 shared CPUs)
set -u; R=$(cd "$(dirname "$0")" && pwd); C="python3 $R/phase3_1/mutation/campaign.py"; export OPENBLAS_NUM_THREADS=1
case "${1:-}" in
  plan) $C --plan "$2" ;;
  shard) $C --shard "$2/$3" ;;
  only) $C --only "$2" ;;
  merge) $C --merge ;;
  survivors) python3 "$R/phase3_1/mutation/survivor_evidence.py" ;;
  all) rm -rf "$R/audit_out/mutation"; $C --shard 1/1 && $C --merge ;;
  *) sed -n '2,10p' "$0"; exit 2 ;;
esac
