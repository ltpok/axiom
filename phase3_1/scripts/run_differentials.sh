#!/bin/sh
# Phase 3.1 differentials vs Phase 3 (named dump compared when OLD supports names). Usage (from phase3_1/raw): sh ../scripts/run_differentials.sh OLD NEW N
O=$1; N=$2; K=${3:-3000}; S=$(dirname "$0"); export OPENBLAS_NUM_THREADS=1
for sd in 20261230 7; do
  python3 -W ignore $S/differential_graph.py $O $N $K $sd > diff_graph_seed$sd.log 2>&1
  python3 -W ignore $S/differential_direct_api.py $O $N $K $sd > diff_direct_api_seed$sd.log 2>&1
  python3 -W ignore $S/differential_old_vs_new.py $O $N $K $sd > diff_text_seed$sd.log 2>&1; mv differential_result.json diff_text_seed$sd.json
done
python3 -W ignore $S/differential_malformed.py $O $N $K 5 > diff_malformed.log 2>&1
python3 $S/guard_order_and_dump.py $O $N > guard_order_and_dump.log 2>&1
