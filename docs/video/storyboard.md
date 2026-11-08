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
| 5 | What it costs in hardware | 2:40–3:20 | Clips INT4_04 and FP16_01 (reports side by side), then the comparison table | FP16 MAC baseline: 290 LUT, 4 DSP. INT4 decode: 225 LUT, 2 DSP, 78 cycles, timing met at 100 MHz. NF4/MXFP4 rows when available. | `results/raw/synth.csv` |
| 5b | What it costs in accuracy | 3:20–3:50 | Clips RESULTS_01 (accuracy run summary), RESULTS_02 (Pareto chart) | On GPT-2 small: NF4 has 24% less weight error than INT4, MXFP4 33% more. Perplexity: FP16 26.2, NF4 28.0, INT4 28.8, MXFP4 30.8. Same ranking both ways. | `results/raw/accuracy_gpt2_*.csv`, `results/raw/ppl_gpt2_*.csv` |
| 6 | Takeaway | 3:50–4:25 | Comparison table highlight, team on camera (TALK) | One-sentence answer to the question, what surprised us, what is next. | — |
| 7 | Credits | 4:25–4:40 | Names, advisor, SPARK-UP, repo link | — | — |

## Open items before recording
- MXFP4 HLS numbers (David) for scene 5.
- ~~Same datatype for all kernels~~ Done: #8 merged with FP16 (`half`) scale/output, same as the FP16 MAC.
- NF4 HLS numbers (who builds the unit?) for scene 5.
- Scene 5b needs no new runs; rerun the accuracy/perplexity scripts after PR #17 merges so the CSVs carry the merged commit.
- Comparison table built from `results/raw/synth.csv` (script, not hand-typed).

Clip-by-clip commands: `docs/video/shot_list.md`.

## How to record (conventions from the shot log)
- OBS, 1920x1080, 30 fps, MP4. Cursor hidden. Notifications off (Windows Focus / Do Not Disturb).
- Editor font ~20 pt, terminal font ~20 pt, one window filling the screen.
- File names: `MMDD_SECTION_##_short-description.mp4`, SECTION = INT4, FP16, MXFP4, RESULTS, TALK, BROLL.
- 2–3 s of still screen at the start and end of each clip; pause 5–8 s on key lines.
- One clip per moment. Log each clip in the shot log right after recording.
