# Measurement protocol (CPU)

Follow this for every number that might end up in a plot. If you deviate, write it in the experiment log.

## 1. Record the machine (automatic)
`cpu/scripts/run_baseline.sh` writes a `.machine.txt` next to each CSV with: date, git commit (+`-dirty`), CPU model (`lscpu`), kernel, core count, pinned core, governor, turbo state, compiler version, reps/warmup. **Never report a number without its `.machine.txt`.** Results from different machines are never mixed in one plot without labeling.

## 2. Environment
- Laptop **plugged in**, performance power profile, other apps closed (browser, IDE indexing, Discord…).
- **CPU governor:** set to `performance` if you can:
  `sudo cpupower frequency-set -g performance` (or `echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`).
- **Turbo boost:** either disable it for all runs or leave it on for all runs, and record which. Disabled = more stable numbers; enabled = closer to real use. Default for this project: **disabled for controlled comparisons** where possible
  (Intel: `echo 1 | sudo tee /sys/devices/system/cpu/intel_pstate/no_turbo`; AMD: `echo 0 | sudo tee /sys/devices/system/cpu/cpufreq/boost`).
- Thermal: if the laptop throttles (check `watch -n1 "grep MHz /proc/cpuinfo"`), let it cool between sweeps.
- VMs / WSL2: timing works, but hardware counters often show `<not supported>`. Use bare-metal Linux for `perf` numbers.

## 3. Pinning
- Single-thread runs: `taskset -c 2 ./gemv_bench ...` (avoid core 0; it handles most interrupts). On hybrid Intel CPUs (P-cores + E-cores) **pin to a P-core** and note which.
- Multi-thread runs (Week 3): `OMP_PROC_BIND=spread OMP_PLACES=cores`, one thread per physical core first.

## 4. Warmup and repeats
- Warmup: ≥5 untimed calls (fills caches/TLB, triggers page faults, ramps frequency).
- Repeats: ≥30 timed calls for reported results (`--reps 30`); smoke tests can use fewer but are never reported.
- Report the **median** as the main number, with min/max (and IQR when we add it). If max/median > 1.5, investigate before using the data.
- Each call is timed individually with `std::chrono::steady_clock`. For very short calls (< ~10 µs) timer overhead matters → use a larger shape or batch calls (TODO if needed).

## 5. Derived metrics (how the harness computes them)
- FLOPs per GEMV = 2·M·N.
- Bytes per GEMV (compulsory-traffic model) = bytes_per_weight·M·N + 4·N + 4·M (x and y currently FP32).
- `gflops = FLOPs / median_ns`, `gbps = bytes / median_ns`, arithmetic intensity = FLOPs / bytes.
- `gbps` is a **model**, not measured traffic. Small shapes that fit in cache can exceed the STREAM roof; that means "cache-resident", not "faster than DRAM". Use `perf` LLC-miss counts to check.

## 6. Bandwidth roof
- `cpu/stream/run_stream.sh` → `results/stream.csv`. Use **Triad** at the matching thread count. Array size must be ≥ 4× LLC (the script warns).
- Re-run STREAM whenever the machine/power settings change.

## 7. Hardware counters
- `cpu/scripts/perf_counters.sh <precision> <M> <N> <reps>`: cycles, instructions, cache-misses, LLC-load-misses.
- Needs `/proc/sys/kernel/perf_event_paranoid` ≤ 2. Counts include setup + correctness check; use large reps so the timed loop dominates (TODO: region markers).

## 8. Raw data rules
- Raw CSVs + `.machine.txt` committed to `results/raw/`. Never edit them by hand.
- Plots only from scripts in `analysis/`, written to `results/processed/` (PNGs are gitignored; regenerate them).
