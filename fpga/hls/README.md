# FPGA decode + MAC datapaths (Vitis HLS) — placeholder, Weeks 5–6

Nothing here yet. Week 3 learning task: an HLS "hello world" (vector add) that passes
C simulation and synthesizes. No board needed.

## Plan
One HLS unit per weight format. Each unit = **decode stage** (4-bit weight → FP16) + **MAC stage** (FP16 × FP16 activation, accumulate). Only the decode stage differs between formats.

| Unit | Decode stage | Status |
|---|---|---|
| `int4/` | signed 4-bit × per-group FP16 scale | MVP (Week 5) |
| `nf4/` | 16-entry codebook ROM lookup × absmax scale | Core (Week 5–6) |
| `mxfp4/` | E2M1 decode + shared E8M0 scale as exponent shift | Core (Week 6, cut last) |
| `common/` | shared MAC/adder tree, testbench helpers | — |

## Rules (from the proposal, §4.2)
- Decode stage synthesized **alone and inside the unit**, so its cost is reported separately from the MAC (otherwise the big FP16 MAC hides format differences; see `docs/decisions.md` D-001).
- Same lanes P (sweep 8/16/32), same target clock (10 ns / 100 MHz), same accumulator format.
- Target part: xc7z020clg400-1 (PYNQ-Z2 / Zybo Z7-20 class); add the lab board's part if different.
- Resources/f_max from Vivado post-place-and-route (out-of-context), not only HLS estimates.
- C-sim must be bit-exact against the Python golden vectors from `analysis/accuracy/`.
- Report bits/weight including scales: INT4 g32 + FP16 = 4.5; NF4 g64 + FP16 = 4.25; MXFP4 g32 + E8M0 = 4.25.

## Toolchain
AMD Vivado / Vitis HLS (free Standard edition supports xc7z020). Large install (~50–100 GB): start the download early. Project dirs (`proj_*`, `solution*`, `.Xil`) are gitignored; commit only sources, Tcl scripts, and exported reports (`csynth.rpt` / `csynth.xml`, utilization/timing summaries).

## Parsing synthesis reports

After C synthesis, each solution writes `syn/report/<top>_csynth.xml` (and `.rpt`).
Copy those into `results/raw/hls/` (the Tcl scripts already do this for committed designs)
or leave them under `fpga/hls/**/syn/report/`.

Rebuild the summary CSV (one row per design: part, clocks, timing_met, latency min/max,
II, LUT/FF/DSP/BRAM, source path):

```bash
# Scan fpga/hls and results/raw/hls for any *csynth.xml (no design list hard-coded)
python3 analysis/parse_csynth.py

# Or rebuild from the manifest (adds format/stage/commit for plot_pareto.py)
python3 analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv

# Single report / dry-run
python3 analysis/parse_csynth.py fpga/hls/hello/csynth.xml --dry-run
```

Output defaults to `results/raw/synth.csv`. Missing or malformed reports exit with an
error. FAKE fixtures under `analysis/test_data/fake_csynth/` are for unit tests only —
the parser refuses to write them into `results/`.
