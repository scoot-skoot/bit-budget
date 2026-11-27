# Bit Budget

**Team Bit Budget** · UH SPARK-UP, Fall 2026

Edge LLM decode is mostly memory-bound GEMV. Storing weights in 4 bits cuts traffic, but decoding them (INT4, NF4, MXFP4) costs cycles and logic — the **quantization tax**. This repo measures that cost on CPU and on a small FPGA datapath, with activations held at FP16 so only the weight path changes.

## Layout

```
cpu/           C++ GEMV benchmarks, harness, STREAM + perf scripts
analysis/      Roofline plots, accuracy scripts, HLS csynth parser
fpga/hls/      HLS decode+MAC units (int4, gemv, …)
docs/          decisions, measurement protocol, experiment logs
results/raw/   committed CSVs (+ .machine.txt); never hand-edit
results/processed/  generated figures (gitignored)
```

## Quickstart

Needs: Linux, CMake ≥ 3.16, g++ (GCC ≥ 12 for `_Float16`), Python ≥ 3.10. `perf` optional.

```bash
cmake -S cpu -B cpu/build -DCMAKE_BUILD_TYPE=Release
cmake --build cpu/build -j

cpu/build/gemv_bench --precision fp32 --M 768 --N 768 --reps 30

# optional: memory roof + full sweep
cpu/stream/run_stream.sh
cpu/scripts/run_baseline.sh

python3 -m venv .venv && source .venv/bin/activate
pip install -r analysis/requirements.txt
python analysis/plot_roofline.py "results/raw/gemv_baseline_*.csv" \
  --stream results/raw/stream.csv --peak-gflops 80 -o results/processed/roofline.png

# HLS synthesis summary (csynth.xml under fpga/hls or results/raw/hls)
python3 analysis/parse_csynth.py
# or: python3 analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv
```

### Python only (analysis, plots, accuracy)

The Python side needs no C++ toolchain and runs natively on Linux, macOS, or Windows. The requirements file lives in `analysis/`, so run from the repo root:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r analysis/requirements.txt
```

`--peak-gflops` is a placeholder until you measure peak on your machine. Use `-DBB_NATIVE=OFF` if `-march=native` causes issues.

## Docs

- [`docs/decisions.md`](docs/decisions.md) — locked design choices
- [`docs/measurement_protocol.md`](docs/measurement_protocol.md) — pinning, warmup, reps, CSV rules
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — branches, PRs, review

Team: David Ajao and Trey Dede.

## Status

Week 2 baseline scaffolding (FP32 GEMV + harness). Research kernels (INT4 / NF4 / MXFP4, HLS) TBD.

License: MIT (`LICENSE`). STREAM is fetched at run time under its own license.
