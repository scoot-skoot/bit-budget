#!/usr/bin/env python3
"""plot_pareto.py - accuracy vs hardware cost for the 4-bit formats (the project's main chart).

Left panel:  accuracy vs bits/weight for every config (needs only the accuracy CSVs).
Right panel: accuracy vs decode-stage cost from synthesis (one point per format that has a
             decode row in synth.csv with timing met). Formats without hardware numbers yet
             are listed under the chart, and the title says PRELIMINARY until all three exist.

The hardware NF4 decoder reads an 8-bit codebook ROM, so its point uses the nf4_c8 accuracy.

Usage (from the repo root; newest CSVs are picked up by default):
  python analysis/plot_pareto.py
  python analysis/plot_pareto.py --metric mse --cost DSP
"""
from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

FORMATS = ["int4", "nf4", "mxfp4"]
# Which accuracy config each hardware unit implements: (accuracy format, group)
HW_CONFIG = {"int4": ("int4", 32), "nf4": ("nf4_c8", 64), "mxfp4": ("mxfp4", 32)}
COLORS = {"int4": "#1f77b4", "nf4": "#2ca02c", "nf4_c8": "#98df8a", "mxfp4": "#d62728", "fp16": "#7f7f7f"}
METRIC_LABEL = {"ppl": "WikiText-2 perplexity (lower is better)",
                "mse": "weight MSE, all layers (lower is better)"}
COST_LABEL = {"LUT": "decode LUTs (per 64-weight unit)", "FF": "decode FFs", "DSP": "decode DSP48s"}


def newest(pattern: str) -> Path | None:
    files = sorted(glob.glob(pattern))
    return Path(files[-1]) if files else None


def accuracy_table(metric: str, acc_csv: Path | None, ppl_csv: Path | None) -> pd.DataFrame:
    """One row per (format, group) with columns metric, bits_per_weight."""
    if metric == "ppl":
        if ppl_csv is None:
            sys.exit("error: no perplexity CSV (run analysis/accuracy/perplexity.py)")
        df = pd.read_csv(ppl_csv)
        df = df[df["format"] != "fp32"]
        return df.rename(columns={"ppl": "metric"})[["format", "group", "bits_per_weight", "metric"]]
    if acc_csv is None:
        sys.exit("error: no accuracy CSV (run analysis/accuracy/accuracy.py)")
    df = pd.read_csv(acc_csv)
    df["sq"] = df["mse"] * df["numel"]
    agg = df.groupby(["format", "group"], as_index=False).agg(
        sq=("sq", "sum"), numel=("numel", "sum"), bits_per_weight=("bits_per_weight", "first"))
    agg["metric"] = agg["sq"] / agg["numel"]
    return agg[["format", "group", "bits_per_weight", "metric"]]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--metric", choices=["ppl", "mse"], default="ppl")
    ap.add_argument("--cost", choices=["LUT", "FF", "DSP"], default="LUT")
    ap.add_argument("--accuracy", type=Path, default=newest("results/raw/accuracy_gpt2_*.csv"))
    ap.add_argument("--ppl", type=Path, default=newest("results/raw/ppl_gpt2_*.csv"))
    ap.add_argument("--synth", type=Path, default=Path("results/raw/synth.csv"))
    ap.add_argument("-o", "--out", type=Path, default=None)
    args = ap.parse_args(argv)
    out = args.out or Path(f"results/processed/pareto_{args.metric}_{args.cost.lower()}.png")

    acc = accuracy_table(args.metric, args.accuracy, args.ppl)
    acc = acc[acc["format"] != "fp16"]

    hw = pd.DataFrame()
    if args.synth.exists():
        s = pd.read_csv(args.synth)
        s = s[(s["stage"] == "decode") & (s["timing_met"].astype(str) == "True")]
        hw = s[s["format"].isin(FORMATS)].drop_duplicates("format", keep="last")
    missing = [f for f in FORMATS if f not in set(hw.get("format", []))]

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), dpi=130)

    for _, r in acc.iterrows():
        left.scatter(r["bits_per_weight"], r["metric"], color=COLORS.get(r["format"], "k"), s=40, zorder=3)
        left.annotate(f"{r['format']} g{r['group']}", (r["bits_per_weight"], r["metric"]),
                      textcoords="offset points", fontsize=8,
                      xytext=(5, -11) if r["format"] == "nf4" else (5, 3))  # nf4 and nf4_c8 sit almost on top of each other
    left.set_xlabel("bits per weight, incl. scales (b/w)")
    left.set_ylabel(METRIC_LABEL[args.metric])
    left.set_title("Accuracy vs storage (GPT-2 small, RTN)")
    left.grid(alpha=0.3)

    for _, h in hw.iterrows():
        fmt, g = HW_CONFIG[h["format"]]
        row = acc[(acc["format"] == fmt) & (acc["group"] == g)]
        if row.empty:
            continue
        y = row["metric"].iloc[0]
        right.scatter(h[args.cost], y, color=COLORS[h["format"]], s=60, zorder=3)
        right.annotate(f"{h['format']} ({fmt} g{g})", (h[args.cost], y),
                       textcoords="offset points", xytext=(5, 3), fontsize=8)
    right.set_xlabel(f"{COST_LABEL[args.cost]}, Vitis HLS estimate @ 10 ns")
    right.set_ylabel(METRIC_LABEL[args.metric])
    right.set_title("Accuracy vs decode cost" + ("  [PRELIMINARY]" if missing else ""))
    right.grid(alpha=0.3)
    if missing:
        right.text(0.02, 0.02, "no hardware numbers yet: " + ", ".join(missing),
                   transform=right.transAxes, fontsize=8, color="0.4")

    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    print(f"saved {out}" + (f"  (missing hardware: {', '.join(missing)})" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
