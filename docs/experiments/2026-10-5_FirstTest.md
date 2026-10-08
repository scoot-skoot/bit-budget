# Experiment log — FP32 GEMV Day 1 baseline (WSL2)

| Field | Value |
|---|---|
| Date / time (CT) | 2026-10-05, ~3:32 PM CT (CSV timestamp 2026-10-05T16:35:06-0500) |
| Who ran it | David Ajao |
| Git commit | `00115b3` (commit that logged this CSV; run itself was unpinned) |
| Machine | Acer Nitro, WSL2 Linux. Full `lscpu` not captured at run time — see `results/raw/gemv_fp32_768_wsl2_day1.machine.txt`. |
| Power / governor / turbo | Plugged in: unknown. Governor: not exposed in WSL2. Turbo: not exposed in WSL2. |
| Build config | `cmake -DCMAKE_BUILD_TYPE=Release -DBB_NATIVE=ON` (from `cpu/`) |
| Command(s) | `gemv_bench` FP32 768×768 (default warmup/reps; unpinned) |
| Output file(s) | `results/raw/gemv_fp32_768_wsl2_day1.csv`, `results/raw/gemv_fp32_768_wsl2_day1.machine.txt` |

## Question / hypothesis
What is this run meant to show? What did you expect (write it BEFORE running)?

The goal for this run was to establish a reproducible FP32 CPU GEMV baseline for the Bit-Budget experiments.

The baseline reading should show that:

- the pipeline builds cleanly and correctly
- the GEMV implementation produces correct (reasonable) results
- the measurement harness produces stable, repeatable timings

## Settings
- Matrix: M=768, N=768
- Precision: FP32
- Threads: 1
- Warmup: 5
- Timed repetitions: 30
- Kernel: gemv_naive
- Build: Release
- Native optimizations: ON
- Pinning: none (future: `taskset` to pin)
- CPU affinity observed: CPU 0–7 (0xff)
- CPU governor: not exposed in WSL2
- Turbo: not exposed in WSL2

## Results
Source of truth: `results/raw/gemv_fp32_768_wsl2_day1.csv` (median_ns / gflops / gbps from that file).

- M=N=768, Correctness: PASS
- Median: 653340 ns (653.340 µs)
- Min: 552842 ns · Max: 819703 ns
- Throughput: 1.806 GFLOP/s
- Effective bandwidth: 3.621 GB/s (compulsory-traffic model, not measured DRAM bandwidth)
- Arithmetic intensity: ≈ 0.50 FLOP/B
- Max/median: 819703 / 653340 ≈ **1.25** (under the protocol's 1.5 investigation threshold)

## Observations / surprises
I just wanted to get it up and running so I did not follow best practices for testing (keeping external apps closed, etc.)

- Correctness check passed with a maximum normalized error of 1.402e-07.
- The measured arithmetic intensity is approximately 0.5 FLOP/B, consistent with the expected low arithmetic intensity of GEMV.
- The reported GB/s is an effective bandwidth derived from the compulsory-traffic model, not a direct measurement of DRAM bandwidth.
- An earlier draft of this log cited 687.148 µs / 1.717 GFLOP/s; those numbers did not match the CSV. **This revision reconciles the log to the CSV** (653.340 µs / 1.806 GFLOP/s). With the CSV numbers, max/median ≈ 1.25 and does **not** exceed the 1.5 threshold.
- The benchmark is currently single-threaded and was not pinned to a specific CPU core.

## Problems & fixes
- WSL2 does not expose CPU governor / turbo sysfs entries useful for the template.
- Log vs CSV mismatch fixed 2026-10-08 (cleanup commit).

## Next step
STREAM bandwidth measurement + `perf` smoke / pinned FP32 run (Week 2).
