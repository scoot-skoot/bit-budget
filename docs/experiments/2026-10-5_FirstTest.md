| Field | Value |
|---|---|
| Date / time (CT) | 3:32 PM|
| Who ran it | David Ajao |
| Git commit | N/A |
| Machine | hostname, CPU model (`lscpu`), RAM, OS/kernel | Acer Nitro 
| Power Y / governor ?  / turbo ? | 
| Build config | `cmake -DCMAKE_BUILD_TYPE=Release -DBB_NATIVE=ON` |

M=N=768
Correctness: PASS
Median: 687.148 us
Throughput: 1.717 GFLOP/s
Effective bandwidth: 3.442 GB/s
Arithmetic intensity: 0.499 FLOP/B


## Question / hypothesis
What is this run meant to show? What did you expect (write it BEFORE running)?

The goal for this run was to establish a reproducible FP32 CPU GEMV baseline for the Bit-Budget experiments.

The baseline reading should show that the 

- pipeline builds cleanly and correctly
- the GEMV implementation produces correct (reasonable) results
- the measurement harness produces stable, repeatable timeings

## Settings
Shapes (M×N), precision(s), threads, pinned core, warmup, reps, anything non-default.
- Matrix: M=768, N=768
- Precision: FP32
- Threads: 1
- Warmup: 5
- Timed repetitions: 30
- Kernel: gemv_naive
- Build: Release
- Native optimizations: ON
- Pinning: None (For future use taskset to pin)
- CPU affinity: CPU 0-7 (0xff)
- CPU governor: Not Exposed in WSL2
- Turbo: Not exposed through WSL2
## Results
FP32 GEMV baseline
M=N=768
Correctness: PASS
Median: 687.148 us
Throughput: 1.717 GFLOP/s
Effective bandwidth: 3.442 GB/s
Arithmetic intensity: 0.499 FLOP/B

## Observations / surprises
I just wanted to get it up and running so I did not follow best practices for testing (keeping external apps closed, etc.)

- Correctness check passed with a maximum normalized error of 1.402e-07.

- The measured arithmetic intensity is approximately 0.5 FLOP/B, consistent with the expected low arithmetic intensity of GEMV.

- The reported 3.442 GB/s is an effective bandwidth derived from the compulsory-traffic model, not a direct measurement of DRAM bandwidth.

- The maximum runtime (1270.936 µs) is approximately 1.85× the median (687.148 µs), exceeding the protocol's max/median > 1.5 investigation threshold.

- This run should therefore be treated as an initial baseline/smoke measurement rather than evidence of highly stable timing until the controlled measurement environment is verified.

- The benchmark is currently single-threaded and has not yet been pinned to a specific CPU core.

## Problems & fixes
Next tests should be ran according to specification
(Timing stability may require further investigation)

## Next step
