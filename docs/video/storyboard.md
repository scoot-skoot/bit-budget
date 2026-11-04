# Video storyboard (SPARK-UP symposium, Nov 20)

- Length: 3 to 5 minutes (from the shot log). Confirm against the SPARK-UP video rules before the edit.
- Editor: Sragvi. Footage and script handoff: Fri Nov 13. Recording window: Nov 9 to 13.
- Rule: every number on screen traces to a file in `results/raw/`.

## Scene list

| # | Scene | Time | On screen | Voiceover points | Source |
|---|---|---|---|---|---|
| 1 | The question | 0:00–0:25 | Title card, then a 4-bit weight next to a 16-bit one | "What does a 4-bit weight actually cost?" Edge LLMs store weights in 4 bits to save memory, but each weight must be decoded before use. | — |
| 2 | Why memory matters | 0:25–1:05 | `results/processed/roofline.png` | GEMV (batch-1 decode) sits at 0.5 FLOP/byte, far left of the 4.35 FLOP/byte ridge: memory-bound. It reaches 1.8 GFLOP/s, 20% of the 18.4 GB/s STREAM roof. Fewer bytes per weight helps; a faster multiplier does not. | `stream.csv`, `gemv_fp32_768_wsl2_day1.csv` |
| 3 | Three ways to store 4 bits | 1:05–1:45 | One picture of INT4 (evenly spaced), MXFP4 (E2M1 + power-of-two scale), NF4 (16-entry codebook) | INT4: integer x FP16 scale per 32. MXFP4: tiny float, shared 2^k scale, 4.25 bits/weight. NF4: lookup table tuned to bell-shaped weights. | `cpu/decode/*.hpp` |
| 4 | Building it in hardware | 1:45–2:40 | Clips INT4_01 (kernel), INT4_02 (testbench), INT4_03 (C sim PASS) | Same flow for every format: C++ kernel, testbench checks every code, Vitis HLS turns it into a circuit for the Zynq-7020 (PYNQ-Z2), 100 MHz. | `fpga/hls/int4/` |
| 5 | What it costs | 2:40–3:40 | Clips INT4_04 and FP16_01 (reports side by side), then the comparison table | FP16 MAC baseline: 290 LUT, 4 DSP. INT4 decode: 574 LUT, 3 DSP, 76 cycles, timing met. MXFP4 row when available. | `results/raw/synth.csv` |
| 6 | Takeaway | 3:40–4:20 | Comparison table highlight, team on camera (TALK) | One-sentence answer to the question, what surprised us, what is next. | — |
| 7 | Credits | 4:20–4:35 | Names, advisor, SPARK-UP, repo link | — | — |

## Open items before recording
- MXFP4 HLS numbers (David) for scene 5.
- Same datatype for all kernels: the INT4 kernel uses `float` scale/output, the FP16 MAC uses `half`. Decide at the weekend sync whether to re-run INT4 in `half` so scene 5 compares like with like.
- Comparison table built from `results/raw/synth.csv` (script, not hand-typed).

## How to record (conventions from the shot log)
- OBS, 1920x1080, 30 fps, MP4. Cursor hidden. Notifications off (Windows Focus / Do Not Disturb).
- Editor font ~20 pt, terminal font ~20 pt, one window filling the screen.
- File names: `MMDD_SECTION_##_short-description.mp4`, SECTION = INT4, FP16, MXFP4, RESULTS, TALK, BROLL.
- 2–3 s of still screen at the start and end of each clip; pause 5–8 s on key lines.
- One clip per moment. Log each clip in the shot log right after recording.
