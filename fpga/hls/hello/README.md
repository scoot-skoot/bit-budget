# HLS hello world: vector_add

Adds two 64-element float arrays. The design is tiny on purpose: it is here to learn the
flow (C simulation, C synthesis, reading the report) that every decode kernel uses.

## Settings
- Part `xc7z020clg400-1` (PYNQ-Z2), clock 10 ns (100 MHz), Vitis HLS 2026.1
- Top function `vector_add`, testbench `vector_add_tb.cpp`

## Steps
1. From the repo root: `vitis-run --mode hls --tcl fpga/hls/hello/run_hls.tcl`
   (IDE equivalent: new HLS component, set part and clock, add the source and the
   testbench, set the top function, then run C Simulation and C Synthesis).
2. C Simulation prints `PASS`.
3. C Synthesis writes the report; the script copies it here as `csynth.rpt` and `csynth.xml`.

## Problems hit
- Vitis 2026.1 has no standalone `vitis_hls` command any more. Scripted runs go through
  `vitis-run --mode hls --tcl <script>`, which still accepts the classic Tcl commands
  (`open_project`, `set_part`, `csim_design`, `csynth_design`).

## Results (2026-11-03)
| Metric | Value |
|---|---|
| LUT | 481 |
| FF | 293 |
| DSP | 2 |
| BRAM | 0 |
| Estimated clock (ns) | 7.256 (est. Fmax 137.8 MHz) |
| Latency (cycles) | 70 |

The loop pipelines at II = 1 (depth 6), so 64 adds take 64 + 6 cycles. Almost all of the area
is the single FP32 adder (`fadd`: 2 DSP, 205 FF, 390 LUT) that HLS reuses for every element.
