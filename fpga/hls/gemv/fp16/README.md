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
- Expect II > 1 from the float accumulation dependency (PIPELINE is set explicitly so the report shows it).
- `_Float16` is GCC/Clang only (not MSVC); local C sim assumes g++/Clang.
