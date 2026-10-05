#!/usr/bin/env bash
# run_baseline.sh - build + run the Week-2 GEMV baseline sweep, pinned to one core.
#
# Usage: cpu/scripts/run_baseline.sh [--quick] [--core N] [--reps N]
#   --quick   small shapes, few reps (smoke test only; don't report these numbers)
# Output: results/raw/gemv_baseline_<host>_<timestamp>.csv  + matching .machine.txt
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CPU_DIR="$ROOT/cpu"
OUT_DIR="$ROOT/results/raw"
CORE=2          # avoid core 0 (interrupts/housekeeping)
REPS=30
WARMUP=5
QUICK=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --quick) QUICK=1; shift ;;
    --core)  CORE="$2"; shift 2 ;;
    --reps)  REPS="$2"; shift 2 ;;
    *) echo "unknown arg $1"; exit 2 ;;
  esac
done

NCPU=$(nproc)
if (( CORE >= NCPU )); then CORE=$((NCPU - 1)); fi

# GPT-2 small linear-layer shapes (M x N, y = W x). See docs/decisions.md D-002.
if (( QUICK )); then
  SHAPES=("256 256" "256 1024")
  REPS=5; WARMUP=2
else
  SHAPES=("768 768" "768 3072" "3072 768")
fi
PRECISIONS=(fp32 fp16)

echo "[build] configuring + building (Release)"
cmake -S "$CPU_DIR" -B "$CPU_DIR/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$CPU_DIR/build" -j >/dev/null
BIN="$CPU_DIR/build/gemv_bench"

mkdir -p "$OUT_DIR"
STAMP=$(date +%Y%m%d_%H%M%S)
HOST=$(hostname -s)
TAG=$([[ $QUICK == 1 ]] && echo "smoke" || echo "baseline")
CSV="$OUT_DIR/gemv_${TAG}_${HOST}_${STAMP}.csv"
META="${CSV%.csv}.machine.txt"

# Record machine info next to the CSV (reproducibility rule #3).
{
  echo "date: $(date -Iseconds)"
  echo "git_commit: $(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo none)$(git -C "$ROOT" diff --quiet 2>/dev/null || echo '-dirty')"
  echo "host: $HOST"
  echo "kernel: $(uname -r)"
  echo "cpu_model: $(lscpu | sed -n 's/^Model name:[[:space:]]*//p')"
  echo "nproc: $NCPU"
  echo "pinned_core: $CORE"
  echo "governor: $(cat /sys/devices/system/cpu/cpu$CORE/cpufreq/scaling_governor 2>/dev/null || echo unavailable)"
  echo "turbo_no_turbo: $(cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null || echo unavailable)"
  echo "compiler: $(c++ --version | head -1)"
  echo "reps: $REPS warmup: $WARMUP"
  echo "--- lscpu ---"; lscpu
} > "$META"

for shape in "${SHAPES[@]}"; do
  read -r M N <<<"$shape"
  for p in "${PRECISIONS[@]}"; do
    taskset -c "$CORE" "$BIN" --precision "$p" --M "$M" --N "$N" \
      --warmup "$WARMUP" --reps "$REPS" --threads 1 --csv "$CSV"
  done
done

echo
echo "[done] results : $CSV"
echo "[done] machine : $META"
