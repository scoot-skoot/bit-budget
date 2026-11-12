# INT4 GEMV (decode + MAC)

Single-lane end-to-end INT4 GEMV for the quantization-tax comparison against the
FP16 GEMV baseline (`gemv/fp16`, float accumulator + plain `PIPELINE` as in PR #19).
Same template: **one 64-element dot product** (one output), FP16 activations,
float accumulator. Weights arrive as packed INT4 plus two per-group FP16 scales
(g=32) and are decoded inline with the same semantics as `fpga/hls/int4/int4_decode`.

## Files
- Top function: `gemv_int4`
- Source: `gemv_int4.cpp` (+ `gemv_int4.hpp`)
- Testbench: `gemv_int4_tb.cpp`
- FP16 typedef: `fp16_type.hpp` (`half` under Vitis HLS, `_Float16` under g++/Clang)
- Depends on: `cpu/decode/int4.hpp` (`unpack_int4`, included by relative path)

## Quick check without Vitis (local C sim)
From repo root:
```
g++ -std=c++17 fpga/hls/gemv/int4/gemv_int4.cpp fpga/hls/gemv/int4/gemv_int4_tb.cpp -o gemv_int4_tb && ./gemv_int4_tb
```

## Vitis HLS settings
- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz) — same target for every HLS unit
- Top: `gemv_int4`
- Add source and testbench files **by path from the repo** (don't copy them into
  the project), so the relative include to `cpu/decode/int4.hpp` resolves.

## Steps
1. Run C Simulation (should PASS). Tolerance is absolute 1e-3 (FP16-scale; see TB).
2. Run C Synthesis.
3. Record LUT / FF / DSP / BRAM, latency, and II from `csynth.rpt` (save under `results/raw/hls/`).

## Scripted run
Instead of the IDE, from the repo root (`vitis-run` is in `<Vitis install>/bin`):

    vitis-run --mode hls --tcl fpga/hls/gemv/int4/run_hls.tcl

This runs C simulation, then C synthesis with the settings above, and copies the
reports to `results/raw/hls/`.

## Notes
- Accumulator is `float`; after decode, both FP16 operands are cast to `float`
  before the multiply — same MAC as `gemv_fp16` so the resource delta is decode.
- `gemv_loop` uses a plain `#pragma HLS PIPELINE` (no forced `II=1`), matching
  PR #19’s FP16 GEMV timing fix. A float add depends on the previous iteration’s
  sum, so II=1 is not reachable at 10 ns; forcing it made the FP16 baseline stretch
  the clock to ~46.7 ns. Unforced, that baseline achieved II=6 at 7.256 ns.
- `_Float16` is GCC/Clang only (not MSVC); local C sim assumes g++/Clang.
- Synthesis has **not** been run in CI/this VM (no Vitis here) — still pending for Trey.
