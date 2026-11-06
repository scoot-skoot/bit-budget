# FP16 MAC baseline (no decode)

64-element FP16 dot product. This is the "no-decode" baseline: the INT4 and MXFP4 kernels
put a decode stage in front of the same FP16 math, so subtracting this row shows what the
decoding itself costs.

## Files
- Top function: `fp16_mac` in `fp16_mac.cpp`
- Testbench: `fp16_mac_tb.cpp` (inputs are multiples of 1/16, so the sum, 126, is exact in FP16)
- `run_hls.tcl`: scripted C simulation + C synthesis
- `csynth.rpt`, `csynth.xml`: exported synthesis report

## Settings (same for every design)
- Part `xc7z020clg400-1`, clock 10 ns (100 MHz), Vitis HLS 2026.1
- N = 64, `half` type from `hls_half.h`, `half` accumulator, no pragmas (kept exactly as in the task sheet)

## How to run
From the repo root:

    vitis-run --mode hls --tcl fpga/hls/fp16_mac/run_hls.tcl

Or in the Vitis IDE: new HLS component, same part and clock, add `fp16_mac.cpp` as source,
`fp16_mac_tb.cpp` as testbench, top `fp16_mac`, then C Simulation and C Synthesis.

## Results (2026-11-03)
| Metric | Value |
|---|---|
| FP16 type used | `half` (`hls_half.h`) |
| C simulation | PASS (expected 126, got 126) |
| LUT | 290 |
| FF | 303 |
| DSP | 4 |
| BRAM_18K | 0 |
| Estimated clock (ns) | 6.865 (est. Fmax 145.7 MHz) |
| Latency (cycles) | 454 |

Breakdown: the FP16 adder (`hadd`) is 2 DSP, 145 FF, 108 LUT; the FP16 multiplier (`hmul`) is
2 DSP, 91 FF, 36 LUT.

## Notes
- The loop pipelines at II = 7, not 1: each `acc +=` waits for the previous FP16 add
  (6-cycle `hadd`), so 64 iterations take about 7 x 64 cycles. That is the loop-carried
  dependency the task sheet predicted. Fixing it (partial sums, adder tree) would change the
  baseline, so it is left as written.
- The INT4 decode kernel (PR #8) first used `float` for the scale and outputs (an FP32 `fmul`,
  3 DSP, 321 LUT). The merged version uses FP16 like this baseline (one `hmul`; 225 LUT, 2 DSP),
  so the two are now the same datatype.
- PR #9 (`gemv_fp16`) is a second FP16 baseline with a float accumulator; as of 0f87c0b it misses
  timing (II = 1 on a 32-bit float add). We should keep one baseline.
