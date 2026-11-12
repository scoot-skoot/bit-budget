# FP16 GEMV baseline (no decode)

Single-lane FP16×FP16 dot-product baseline for the end-to-end GEMV comparison.
Same HLS template as the quantized GEMV kernels, but weights are already FP16
(no 4-bit decode stage). This is **one 64-element dot product** (one output),
not a full multi-row GEMV.

## Files
- Top function: `gemv_fp16`
- Source: `gemv_fp16.cpp` (+ `gemv_fp16.hpp`)
- Testbench: `gemv_fp16_tb.cpp`
- FP16 typedef: `fp16_type.hpp` (`half` under Vitis HLS, `_Float16` under g++/Clang)

## Quick check without Vitis (local C sim)
From repo root:
```
g++ -std=c++17 fpga/hls/gemv/fp16/gemv_fp16.cpp fpga/hls/gemv/fp16/gemv_fp16_tb.cpp -o gemv_fp16_tb && ./gemv_fp16_tb
```

## Vitis HLS settings
- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz) — same target for every HLS unit
- Top: `gemv_fp16`

## Steps
1. Run C Simulation (should PASS).
2. Run C Synthesis.
3. Record LUT / FF / DSP / BRAM, latency, and II from `csynth.rpt` (save under `results/raw/`).

## Notes
- Accumulator is `float`; both FP16 operands are cast to `float` before the multiply.
- `gemv_loop` uses a plain `#pragma HLS PIPELINE` (no forced `II=1`). A float add depends on the previous
  iteration's sum, so II=1 is not reachable at 10 ns; forcing it made the tool stretch the clock instead
  (46.7 ns estimated vs 10 ns target). Unforced, the tool picks II=6 and meets timing.
- `_Float16` is GCC/Clang only (not MSVC); local C sim assumes g++/Clang.

## Results (2026-11-10, Vitis HLS 2026.1, `run_hls.tcl`)
| Metric | Value |
|---|---|
| C simulation | PASS (max error 0) |
| Estimated clock | 7.256 ns (+2.70 ns uncertainty, within 10 ns) |
| Loop II achieved | 6 |
| Latency | 393 cycles |
| LUT / FF / DSP / BRAM_18K | 1020 / 683 / 5 / 0 |

Reports: `results/raw/hls/gemv_fp16_csynth.{rpt,xml}`. Rerun with
`vitis-run --mode hls --tcl fpga/hls/gemv/fp16/run_hls.tcl`.
