#!/bin/sh
# Axiom mutation campaign (Phase 3.2 runner). Needs python3 + numpy only. Details: phase3_2/mutation/README.md
# Usage:
#   sh run_mutation_campaign.sh plan N              # shard plan for N shards (estimated seconds per shard)
#   sh run_mutation_campaign.sh shard I N [OUT]     # run shard I of N (1-based) into OUT (default audit_out/mutation)
#   sh run_mutation_campaign.sh only ID[,ID] [OUT]  # run selected mutants (ID or set:ID)
#   sh run_mutation_campaign.sh merge [OUT]         # merge all shard results in OUT and check coverage
#   sh run_mutation_campaign.sh survivors           # standalone equivalence / non-equivalence evidence for survivors
#   sh run_mutation_campaign.sh all                 # everything in one go into a fresh dir (~10 min on 1.5 shared CPUs)
# Phase 3.2: result files are never overwritten (rerun into a new OUT); merge rejects duplicates, unknown or crashed
# units and recomputes every status against expected.json; a process crash is 'crashed', never 'killed'.
set -u; R=$(cd "$(dirname "$0")" && pwd); C="python3 $R/phase3_2/mutation/campaign.py"; export OPENBLAS_NUM_THREADS=1
D="$R/audit_out/mutation"
case "${1:-}" in
  plan) $C --plan "$2" ;;
  shard) $C --shard "$2/$3" --out "${4:-$D}" ;;
  only) $C --only "$2" --out "${3:-$D}" ;;
  merge) $C --merge --out "${2:-$D}" ;;
  survivors) python3 "$R/phase3_2/mutation/survivor_evidence.py" ;;
  all) O="$R/audit_out/mutation_all_$(date -u +%Y%m%dT%H%M%SZ)_$$"; $C --shard 1/1 --out "$O" && $C --merge --out "$O" ;;
  *) sed -n '2,12p' "$0"; exit 2 ;;
esac
