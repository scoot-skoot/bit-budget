# INT4 HLS Decoder

Decodes 32 packed bytes (64 INT4 weights, low nibble first) into 64 FP16 values
using **two** FP16 scales (group size g=32: one scale per 32 weights).

## Files
- Top function: `int4_decode`
- Source: `fpga/hls/int4/int4_decode.cpp` (+ `int4_decode.hpp`)
- Testbench: `fpga/hls/int4/int4_decode_tb.cpp`
- FP16 typedef: `fpga/hls/int4/fp16_type.hpp` (same pattern as `gemv/fp16/fp16_type.hpp` on the GEMV branch; duplicated here until a shared header lands)
- Depends on: `cpu/decode/int4.hpp` (`unpack_int4`, included by relative path)

## Vitis HLS settings
- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz) — same target for every HLS unit
- Add source and testbench files **by path from the repo** (don't copy them into the project), so the relative include resolves.

## Steps
1. Run C Simulation. It should print PASS. Tolerance is relative ~1e-3 (FP16), with a small absolute floor for near-zero expected values.
2. Run C Synthesis.
3. Save the reports to `results/raw/hls/int4_decode_csynth.rpt` and `.xml` (the scripted run does this).

## Quick check without Vitis
From repo root:
```
g++ -std=c++17 fpga/hls/int4/int4_decode.cpp fpga/hls/int4/int4_decode_tb.cpp -o int4_tb && ./int4_tb
```

## Scripted run
Instead of the IDE, from the repo root (`vitis-run` is in `<Vitis install>/bin`):

    vitis-run --mode hls --tcl fpga/hls/int4/run_hls.tcl

This runs C simulation, then C synthesis with the settings above, and copies the reports to
`results/raw/hls/`. Then `python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv`
rebuilds `results/raw/synth.csv`.

## Results (Vitis HLS 2026.1, source at a472876)
| Metric | Value |
|---|---|
| C simulation | PASS (max error 0.00098, within the FP16 tolerance) |
| LUT / FF / DSP / BRAM_18K | 225 / 364 / 2 / 0 |
| Estimated clock | 6.865 ns (target 10 ns, est. Fmax 145.7 MHz) |
| Latency | 78 cycles |
| `decode_loop` | II = 1, depth 14 |

The only arithmetic core is one FP16 multiplier (`hmul`).
