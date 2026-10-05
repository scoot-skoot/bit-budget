#!/usr/bin/env bash
# perf_counters.sh - hardware counters for one GEMV configuration.
#
# Usage: cpu/scripts/perf_counters.sh [precision] [M] [N] [reps]
#   e.g. cpu/scripts/perf_counters.sh fp32 768 3072 200
# Output: results/raw/perf_<precision>_<M>x<N>_<host>_<timestamp>.csv (perf -x, format)
#
# If perf says "Permission denied" / "not supported":
#   cat /proc/sys/kernel/perf_event_paranoid      # needs <= 2 (user-space counting)
#   sudo sysctl kernel.perf_event_paranoid=1      # temporary, until reboot
# In VMs/WSL2 hardware counters are often missing (<not supported>); fall back to
# timing + the analytical byte model (see docs/measurement_protocol.md).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BIN="$ROOT/cpu/build/gemv_bench"
P="${1:-fp32}"; M="${2:-768}"; N="${3:-768}"; REPS="${4:-200}"
CORE=2; (( CORE >= $(nproc) )) && CORE=0

command -v perf >/dev/null || { echo "perf not installed (Debian/Ubuntu: apt install linux-perf / linux-tools-\$(uname -r))"; exit 1; }
[[ -x "$BIN" ]] || { echo "build first: cmake -S cpu -B cpu/build && cmake --build cpu/build"; exit 1; }

mkdir -p "$ROOT/results/raw"
OUT="$ROOT/results/raw/perf_${P}_${M}x${N}_$(hostname -s)_$(date +%Y%m%d_%H%M%S).csv"
EVENTS="cycles,instructions,cache-misses,LLC-load-misses"

echo "[perf] paranoid=$(cat /proc/sys/kernel/perf_event_paranoid 2>/dev/null || echo ?) events=$EVENTS"
# NOTE: counts include setup + correctness check. Use many reps so the timed loop
# dominates, or subtract a --reps 1 run (TODO week3: add markers / perf record).
perf stat -x, -o "$OUT" -e "$EVENTS" -- \
  taskset -c "$CORE" "$BIN" --precision "$P" --M "$M" --N "$N" --warmup 0 --reps "$REPS"

echo "[perf] raw counters -> $OUT"
grep -v '^#' "$OUT" | awk -F, 'NF>2 {printf "  %-20s %s\n", $3, $1}'
if grep -q 'not supported' "$OUT"; then
  echo "[perf] WARNING: counters <not supported> on this machine (common in VMs/WSL2)."
  echo "       Run on bare-metal Linux, or fall back to timing + byte model (docs/measurement_protocol.md)."
fi
