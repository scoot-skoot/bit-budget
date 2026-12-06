# INT4 decoder on the PYNQ-Z2 (board copy)

Board copy of `fpga/hls/int4/` used only to show the decoder works on silicon.
**Cost numbers for the report still come from `fpga/hls/int4/`** (bram ports, HLS synthesis),
not from this copy, which has extra AXI-Lite logic.

## What differs from `fpga/hls/int4/`
Only the interface pragmas in `int4_decode.cpp`: `in`, `scale` and `out` are `s_axilite`
instead of `bram`, so the ARM reads/writes them as memory-mapped registers and the Vivado
design needs no BRAM controllers. The decode loop, header, testbench and `fp16_type.hpp` are
unchanged copies.

## Steps (Vitis HLS / Vivado 2026.1, Windows)
From the repo root, with `<install>` = e.g. `C:\AMDDesignTools\2026.1`:

1. HLS: C sim, synthesis, IP export (about 2 min). C sim must print PASS.

       <install>\Vitis\bin\vitis-run --mode hls --tcl fpga/hls/int4_board/run_hls.tcl

2. Vivado: block design, bitstream (about 15 min).

       <install>\Vivado\bin\vivado -mode batch -source fpga/hls/int4_board/build_bitstream.tcl

   Outputs `fpga/hls/int4_board/overlay/int4_board.bit` and `.hwh` (gitignored).
   `int4_board_bd.tcl` is the exported block design (`write_bd_tcl`), kept for reference.
3. Board: in Jupyter, upload `int4_board.bit`, `int4_board.hwh` and
   `board/int4_board_test.py` into one folder, then run a cell with `%run int4_board_test.py`.

No PYNQ-Z2 board files: the TUL link in the PYNQ-Z2 manual
(`http://www.tul.com.tw/download/pynq-z2.zip`) returned 404 on 2026-12-05. The Zynq PS is
configured by hand instead (50 MHz PS crystal, FCLK_CLK0 = 100 MHz, M_AXI_GP0 on). PYNQ only
reprograms the PL when it loads an overlay; DDR/MIO come from the PYNQ boot image.

## Register map
From `proj_int4_board/solution1/impl/ip/drivers/int4_decode_v1_0/src/xint4_decode_hw.h`.
HLS renames `in`/`out` to `in_r`/`out_r`. IP base address in the block design: `0x40000000`.

| Offset | Contents |
|---|---|
| `0x00` | Control: bit 0 ap_start, bit 1 ap_done (clear on read), bit 2 ap_idle, bit 3 ap_ready, bit 7 auto_restart |
| `0x04` / `0x08` / `0x0c` | Global interrupt enable / IP interrupt enable / IP interrupt status |
| `0x10`-`0x17` | `scale[2]`, FP16, word n = `scale[2n]` in bits 15:0, `scale[2n+1]` in bits 31:16 |
| `0x20`-`0x3f` | `in_r[32]`, uint8, word n = `in_r[4n]` in bits 7:0 ... `in_r[4n+3]` in bits 31:24 |
| `0x80`-`0xff` | `out_r[64]`, FP16, word n = `out_r[2n]` in bits 15:0, `out_r[2n+1]` in bits 31:16 |

## Results (2026-12-05)
| Step | Result |
|---|---|
| C simulation | PASS, max error 0.000977 (same as the original) |
| Vivado implementation | No errors, no critical warnings. WNS +2.440 ns at 100 MHz, WHS +0.046 ns |
| Post-implementation utilization (whole design incl. AXI interconnect) | 694 LUT, 970 FF, 0.5 BRAM tile |
| On board (PYNQ-Z2) | **1472/1472 outputs bit exact** over 23 vectors (3 testbench + 20 random); 1472/1472 within tolerance. Full output: `board/board_run_20261205.txt` |
| Start-to-done wall time from Python | median 63.7 us (min 61.2, max 156.2). This is Python + AXI overhead, NOT the HLS latency (78 cycles = 0.78 us at 100 MHz) |

What the vectors covered: 485 of the 1472 golden outputs needed FP16 rounding (the exact
product was not representable) and 71 were negative zero; the board matched all of them.
No golden output was subnormal, so subnormal handling is **not** tested by this run.

## Test vectors and "bit exact"
`board/int4_board_test.py` runs the three cases from `int4_decode_tb.cpp` (all 16 nibble codes,
scales 0.5/0.37/0) plus 20 seeded random cases (random bytes, FP16 scales of either sign from
about 6e-5 to 256). The golden is NumPy: sign-extended nibble cast to FP16 times the FP16 group
scale, which is one correctly rounded (round-to-nearest-even) FP16 multiply.

Bit exact here means every output has the identical 16-bit pattern as the golden, compared as
`uint16`. The script reports that count and, separately, the count within the testbench
tolerance (relative 1e-3, absolute floor 1e-3). This definition is provisional until David
confirms it. The start-to-done time the script prints includes Python and AXI overhead; it is
not the HLS latency.

Run off-board, the script uses a software model of the register map. That only checks the
packing code, not the hardware.
