# INT4 HLS Decoder

Decodes 32 packed bytes (64 INT4 weights, low nibble first) into 64 floats using one shared scale.

## Files
- Top function: `int4_decode`
- Source: `fpga/hls/int4/int4_decode.cpp` (+ `int4_decode.hpp`)
- Testbench: `fpga/hls/int4/int4_decode_tb.cpp`
- Depends on: `cpu/decode/int4.hpp` (included by relative path)

## Vitis HLS settings
- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz)
- Add source and testbench files **by path from the repo** (don't copy them into the project), so the relative include resolves.

## Steps
1. Run C Simulation. It should print PASS with max error being at most 1e-6.
2. Run C Synthesis.
3. Save the synthesis report (`csynth.rpt`) to `results/raw/int4_decode_csynth.rpt`.

## Quick check without Vitis
From repo root:
g++ -std=c++17 fpga/hls/int4/int4_decode.cpp fpga/hls/int4/int4_decode_tb.cpp -o int4_tb && ./int4_tb