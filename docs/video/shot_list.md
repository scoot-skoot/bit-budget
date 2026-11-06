# Shot list: screen clips

What to record for each clip in `storyboard.md`, and the exact command or file.

## Before recording
1. PRs #11 (FP16 MAC), #12 (INT4 run script), #13 (synthesis parser) and #17 (accuracy) are merged. Then in PowerShell:

       cd C:\Users\kerry\research-project\bit-budget
       git checkout main
       git pull

2. Windows Focus / Do Not Disturb on. OBS: 1920x1080, 30 fps, MP4, cursor hidden.
3. VS Code and terminal font ~20 pt, one window filling the screen.
4. Name each file `MMDD_SECTION_##_short-description.mp4`. Hold the screen still for 2–3 s at the start and end of each clip, and 5–8 s on the key line.

## Clips

| Clip | Scene | What to show | Do this | Hold on |
|---|---|---|---|---|
| INT4_01 | 4 | The decode kernel | Open `fpga/hls/int4/int4_decode.cpp` in VS Code, scroll slowly top to bottom | The line `out[i] = static_cast<fp16_t>(unpack_int4(...)) * scale[group];` |
| INT4_02 | 4 | The testbench | Open `fpga/hls/int4/int4_decode_tb.cpp` | The `pattern` array (all 16 codes) and the three scale cases |
| INT4_03 | 4 | C sim + synthesis running | Terminal: `& "C:\AMDDesignTools\2026.1\Vitis\bin\vitis-run.bat" --mode hls --tcl fpga/hls/int4/run_hls.tcl` (~1–2 min; record it all, the editor cuts) | `INT4 C simulation: PASS`, then `Estimated Fmax` |
| INT4_04 | 5 | INT4 synthesis report | Open `results/raw/hls/int4_decode_csynth.rpt`, scroll to `== Utilization Estimates` | The `Total` row (225 LUT, 364 FF, 2 DSP) |
| FP16_01 | 5 | FP16 MAC baseline report | Open `fpga/hls/fp16_mac/csynth.rpt`, same section | The `Total` row (290 LUT, 4 DSP) |
| RESULTS_00 | 5 | Comparison table built by script | Terminal: `.venv\Scripts\python.exe analysis\parse_csynth.py --manifest results\raw\hls\manifest.csv` | The printed rows |
| RESULTS_01 | 5b | Accuracy on real GPT-2 weights | Terminal: `.venv\Scripts\python.exe analysis\accuracy\accuracy.py` (~1.5 min) | The summary table at the end (format, b/w, rel_err, mse, sqnr_db) |
| RESULTS_02 | 5b | Accuracy vs cost chart | Terminal: `.venv\Scripts\python.exe analysis\plot_pareto.py`, then open `results\processed\pareto_ppl_lut.png` | The whole chart |
| RESULTS_03 | 5b | Perplexity numbers | Don't record the 30-min run. Open `docs/experiments/2026-11-04_gpt2_accuracy_ppl.md` in Markdown preview (Ctrl+Shift+V) | The results table |

Clips for NF4 and MXFP4 (same pattern as INT4_01–04) once those units exist.

## After each clip
Log it in the shot log: file name, scene, what's on screen, any retakes. Footage handoff to the editor is Fri Nov 13.
