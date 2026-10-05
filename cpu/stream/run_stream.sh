#!/usr/bin/env bash
# run_stream.sh - fetch, build and run John McCalpin's STREAM benchmark to measure
# sustainable memory bandwidth (the slanted "memory roof" of our Roofline).
#
# stream.c is NOT vendored in this repo: it has its own license terms (free use, but
# published results must follow the STREAM run rules / naming). We fetch it at run time.
#
# Usage: cpu/stream/run_stream.sh [ARRAY_ELEMS]
#   ARRAY_ELEMS defaults to 40M doubles/array (~320 MB each, ~960 MB total).
#   STREAM rule: each array should be >= 4x the total last-level cache.
# Output: appends rows to results/stream.csv (one per thread count) and saves full
#         stdout logs under results/raw/.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
URL="https://www.cs.virginia.edu/stream/FTP/Code/stream.c"
SRC="$HERE/stream.c"
BIN="$HERE/stream_bin"
ELEMS="${1:-40000000}"
NTIMES=20

if [[ ! -f "$SRC" ]]; then
  echo "[stream] downloading $URL"
  curl -fsSL "$URL" -o "$SRC"
fi

# Sanity check on array size vs LLC.
LLC_KB=$(lscpu -B 2>/dev/null | awk '/^L3 cache:/ {print int($3/1024)}' || true)
if [[ -n "${LLC_KB:-}" && "$LLC_KB" -gt 0 ]]; then
  ARR_KB=$(( ELEMS * 8 / 1024 ))
  if (( ARR_KB < 4 * LLC_KB )); then
    echo "[stream] WARNING: array ${ARR_KB} KB < 4x LLC (${LLC_KB} KB); results will be cache-inflated"
  fi
fi

MCMODEL=""
(( ELEMS * 8 * 3 > 2000000000 )) && MCMODEL="-mcmodel=medium"
echo "[stream] building: gcc -O3 -march=native -fopenmp -DSTREAM_ARRAY_SIZE=$ELEMS -DNTIMES=$NTIMES $MCMODEL"
gcc -O3 -march=native -fopenmp -DSTREAM_ARRAY_SIZE="$ELEMS" -DNTIMES="$NTIMES" $MCMODEL "$SRC" -o "$BIN"

mkdir -p "$ROOT/results/raw"
CSV="$ROOT/results/stream.csv"
[[ -s "$CSV" ]] || echo "timestamp,host,cpu_model,threads,array_elems,copy_gbps,scale_gbps,add_gbps,triad_gbps" > "$CSV"
HOST=$(hostname -s)
CPU_MODEL=$(lscpu | sed -n 's/^Model name:[[:space:]]*//p' | tr ',' ' ')
STAMP=$(date +%Y%m%d_%H%M%S)

for T in 1 "$(nproc)"; do
  LOG="$ROOT/results/raw/stream_${HOST}_${STAMP}_t${T}.log"
  echo "[stream] running with OMP_NUM_THREADS=$T"
  OMP_NUM_THREADS=$T OMP_PROC_BIND=spread OMP_PLACES=cores "$BIN" | tee "$LOG" >/dev/null
  # STREAM prints "Best Rate MB/s" (MB = 1e6 bytes) -> GB/s = /1000
  rate() { awk -v k="$1:" '$1==k {printf "%.3f", $2/1000}' "$LOG"; }
  ROW="$(date -Iseconds),$HOST,$CPU_MODEL,$T,$ELEMS,$(rate Copy),$(rate Scale),$(rate Add),$(rate Triad)"
  echo "$ROW" >> "$CSV"
  echo "  threads=$T  Triad=$(rate Triad) GB/s   (log: ${LOG#$ROOT/})"
  # if both iterations are the same (nproc==1) stop
  [[ "$(nproc)" == "1" ]] && break
done
echo "[stream] appended -> ${CSV#$ROOT/}"
