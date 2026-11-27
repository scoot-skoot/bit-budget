# NF4 HLS Decoder

Decodes 32 packed bytes (64 NF4 weights, low nibble first) into 64 FP16 values using **two** FP16 scales (group size g=32: one scale per 32 weights).

Unlike INT4, which interprets each nibble as a signed integer, NF4 interprets each nibble as an unsigned index into a fixed, nonuniform 16-entry codebook.

The codebook is stored as FP16 constants (256 bits total). Each decoded value is multiplied by its corresponding FP16 group scale.

## Datapath

- Extract the appropriate 4-bit nibble from the packed input byte.
- Use the nibble as an index into the FP16 NF4 codebook.
- Multiply the retrieved FP16 value by the corresponding group scale.
- Write the resulting FP16 weight to the output array.

The decoder targets an initiation interval (II) of 1, matching the INT4 decoder. The primary architectural difference is the replacement of signed integer decoding and integer-to-FP16 conversion with a constant codebook lookup.

## Files

- Top function: `nf4_decode`
- Source: `fpga/hls/nf4/nf4_decode.cpp` (+ `nf4_decode.hpp`)
- Testbench: `fpga/hls/nf4/nf4_decode_tb.cpp`
- FP16 typedef: `fpga/hls/nf4/fp16_type.hpp`
- Depends on: `cpu/decode/nf4.hpp` (`unpack_nf4`, included by relative path)

## Vitis HLS settings

- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz) — same target for every HLS unit.
- Group size: 32 weights.
- Arithmetic: FP16 codebook value × FP16 group scale.
- Add source and testbench files by path from the repo so the relative includes resolve.
- No explicit codebook storage binding is applied in the baseline implementation, allowing Vitis HLS to select the hardware mapping.

## Steps

1. Run C Simulation. It should print PASS. The testbench covers all 16 NF4 encodings, zero scales, fractional scales, and unit scales.
2. Verify decoded values against an independent reference accounting for FP16 codebook and multiplication rounding.
3. Run C Synthesis.
4. Save the reports to `results/raw/hls/nf4_decode_csynth.rpt` and `results/raw/hls/nf4_decode_csynth.xml`.

## Quick check without Vitis

From repo root:

```
g++ -std=c++17 fpga/hls/nf4/nf4_decode.cpp fpga/hls/nf4/nf4_decode_tb.cpp -o nf4_tb && ./nf4_tb
```

## Scripted run

Instead of the IDE, from the repo root:

```
vitis-run --mode hls --tcl fpga/hls/nf4/run_hls.tcl
```

This runs C simulation, then C synthesis with the settings above, and copies the reports to `results/raw/hls/`.

Then:

```
python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv
```

rebuilds `results/raw/synth.csv`, provided the NF4 report has been added to the manifest.

## Results

| Metric | Value |
|---|---|
| C simulation | TBD |
| Maximum error vs FP32 reference | TBD |
| LUT / FF / DSP / BRAM_18K | TBD |
| Estimated clock | TBD |
| Latency | TBD |
| `decode_loop` | Target II = 1 |

The intended arithmetic core is one FP16 multiplier (`hmul`), preceded by a constant NF4 codebook lookup.

## Comparison methodology

The INT4 and NF4 decoders use identical block sizes, group sizes, scale precision, memory interfaces, pipeline directives, FPGA targets, and clock constraints.

This isolates the hardware cost of representation-specific decoding while retaining a common FP16 dequantization datapath.

Both implementations have an effective storage cost of 4.5 bits per weight, including group-scale overhead.