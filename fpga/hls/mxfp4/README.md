# MXFP4 HLS Decoder

Decodes 32 packed bytes (64 E2M1 weights, low nibble first) into 64 FP16 values using **two** E8M0 scales (group size g=32: one scale per 32 weights).

Unlike INT4 and NF4, MXFP4 uses a native floating-point element representation and an exponent-only shared scale.

Each E2M1 element contains one sign bit, two exponent bits, and one mantissa bit. Each E8M0 scale represents a power of two with an exponent bias of 127.

## Datapath

- Extract the appropriate 4-bit nibble from the packed input byte.
- Extract the sign and retrieve the unscaled magnitude as an FP16 bit pattern.
- Apply the E8M0 scale by adjusting the FP16 exponent.
- Handle overflow, subnormal values, underflow, signed zero, and NaN scales.
- Reinterpret the resulting binary16 bit pattern as an FP16 weight.
- Write the decoded value to the output array.

Unlike the INT4 and NF4 implementations, the MXFP4 decoder does not explicitly perform an FP16 multiplication. Scaling is implemented through integer exponent arithmetic and bit manipulation.

## Files

- Top function: `mxfp4_decode`
- Source: `fpga/hls/mxfp4/mxfp4_decode.cpp` (+ `mxfp4_decode.hpp`)
- Testbench: `fpga/hls/mxfp4/mxfp4_decode_tb.cpp`
- FP16 typedef: `fpga/hls/mxfp4/fp16_type.hpp`
- CPU reference: `cpu/decode/mxfp4.hpp` (used by the testbench)

## Vitis HLS settings

- Part: `xc7z020clg400-1` (Zynq-7020 / PYNQ-Z2)
- Clock: 10 ns (100 MHz) — same target for every HLS unit.
- Group size: 32 weights.
- Element format: E2M1 (4 bits).
- Scale format: E8M0 (8 bits).
- Output format: FP16.
- Scaling: integer exponent adjustment.
- Rounding: round to nearest, ties to even.
- Add source and testbench files by path from the repo so the relative includes resolve.

## Steps

1. Run C Simulation. It should print PASS.
2. Verify all 16 E2M1 encodings against all 256 E8M0 scale encodings.
3. Verify randomized packed blocks with independent group scales.
4. Run C Synthesis.
5. Save the reports to `results/raw/hls/mxfp4_decode_csynth.rpt` and `results/raw/hls/mxfp4_decode_csynth.xml`.

The testbench checks numerical equality against an independent CPU reference, including signed zeros, infinity, NaN, and FP16 subnormal values.

## Quick check without Vitis

From repo root:

```
g++ -std=c++17 fpga/hls/mxfp4/mxfp4_decode.cpp fpga/hls/mxfp4/mxfp4_decode_tb.cpp -o mxfp4_tb && ./mxfp4_tb
```

## Scripted run

From the repo root:

```
vitis-run --mode hls --tcl fpga/hls/mxfp4/run_hls.tcl
```

This runs C simulation, then C synthesis with the settings above, and copies the reports to `results/raw/hls/`.

After adding the MXFP4 report to the synthesis manifest, run:

```
python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv
```

## Results

| Metric | Value |
|---|---|
| C simulation | TBD |
| LUT / FF / DSP / BRAM_18K | TBD |
| Estimated clock | TBD |
| Latency | TBD |
| `decode_loop` | Target II = 1 |

The intended arithmetic core consists of exponent adjustment, bit manipulation, and rounding logic rather than an FP16 multiplier.

## Comparison methodology

The INT4, NF4, and MXFP4 decoders use identical workloads, group sizes, memory interface modes, pipeline directives, FPGA targets, and clock constraints.

Unlike INT4 and NF4, MXFP4 uses a native E8M0 shared scale rather than an FP16 scale. The comparison therefore measures the dequantization cost of the complete implemented representation, including its scaling mechanism.

MXFP4 has an effective storage cost of 4.25 bits per weight, including group-scale overhead, compared with 4.5 bits per weight for the INT4 and NF4 implementations.