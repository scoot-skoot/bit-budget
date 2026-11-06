# Experiment log — Vitis HLS synthesis: INT4 decode and FP16 baselines

| Field | Value |
|---|---|
| Date / time (CT) | 2026-11-03 (vector_add, fp16_mac), 2026-11-04 (int4_decode a472876, gemv_fp16 c9312ac), 2026-11-05 (gemv_fp16 0f87c0b rerun, int4_decode rerun on main) |
| Who ran it | Trey (Nov 4–5 runs through Claude Code) |
| Git commit | Source commit per design in `results/raw/hls/manifest.csv`; parser at this branch's HEAD |
| Machine | TREY_LAPTOP, 13th Gen Intel Core i5-13420H, 7.7 GB RAM, Windows 11 Home 10.0.26300 |
| Power / governor / turbo | Not relevant: HLS estimates don't depend on the host machine |
| Build config | AMD Vitis HLS 2026.1, part xc7z020clg400-1, clock 10 ns (100 MHz), clock uncertainty 2.7 ns (default), flow target vivado |
| Command(s) | `vitis-run --mode hls --tcl <design>/run_hls.tcl`, then `python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv` |
| Output file(s) | `results/raw/hls/*_csynth.xml` (+ `.rpt`), `results/raw/synth.csv` |

## Question / hypothesis
What does each unit cost in LUT/FF/DSP/BRAM at a fixed 10 ns clock, and does it meet timing? The FP16 MAC is the no-decode baseline, so decode cost = decode unit vs baseline.

Expected (from the HLS README): every design meets 10 ns; FP16 accumulation loops get II > 1 from the loop-carried add.

## Settings
Single lane, 64 weights per call, no lane sweep (P = 8/16/32 not done yet). Numbers are Vitis HLS **estimates** (C synthesis), not Vivado post-place-and-route.

## Results
From `results/raw/synth.csv`:

| Design | Format / stage | LUT | FF | DSP | BRAM | Est. clock (ns) | Timing met | Latency (cycles) | Loop II |
|---|---|---|---|---|---|---|---|---|---|
| vector_add | hello (not compared) | 481 | 293 | 2 | 0 | 7.256 | yes | 70 | 1 |
| fp16_mac | FP16 baseline | 290 | 303 | 4 | 0 | 6.865 | yes | 454 | 7 |
| int4_decode (#8) | INT4 decode | 225 | 364 | 2 | 0 | 6.865 | yes | 78 | 1 |
| gemv_fp16 (#9) | FP16 baseline | 921 | 551 | 5 | 0 | 46.744 | **no** | 72 | 1 |

C simulation passed for all four.

## Observations / surprises
- INT4 decode is one FP16 multiplier (`hmul`) plus unpacking: 225 LUT, 2 DSP. Before #8 switched to FP16 it used an FP32 multiplier (574 LUT, 3 DSP), larger than the whole FP16 MAC.
- `gemv_fp16` asks for II = 1 on a 32-bit float accumulator. The add needs ~22.6 ns, so HLS chains it in one cycle and the clock estimate becomes 46.7 ns (21 MHz). Same result on c9312ac and 0f87c0b. Not usable until II is relaxed or partial sums are used.
- `fp16_mac` gets II = 7 from the FP16 add dependency, as predicted.

## Problems & fixes
- Nov 5: the first int4_decode C sim on main was killed at startup ("child killed: interrupt"), no output; an identical rerun passed with the same numbers. Treated as a one-off on this machine (possibly antivirus scanning the new csim.exe).
- The HLS README asks for Vivado post-route numbers and a lane sweep; neither is done yet. Proposed to David: single-lane HLS estimates for Friday Nov 6, Vivado runs after if time allows.

## Next step
Synthesize the NF4 and MXFP4 decode units when they exist, plus #9 after the timing fix; add them to the manifest and rebuild `synth.csv`.
