#!/usr/bin/env python3
"""plot_roofline.py - Roofline plot from benchmark CSVs.

Reads:
  * one or more GEMV result CSVs (harness format:
    timestamp,kernel,precision,M,N,threads,median_ns,min_ns,max_ns,gflops,gbps)
  * results/raw/stream.csv (memory roof: Triad GB/s)

Arithmetic intensity (AI) of each point = gflops / gbps (FLOPs per byte of the
compulsory-traffic model in the harness, i.e. "DRAM AI", not measured traffic).

Usage:
  python analysis/plot_roofline.py results/raw/gemv_*.csv \
      --stream results/raw/stream.csv --peak-gflops 80 --threads 1 \n      --peak-note "1 core x 2.5 GHz base x 32 FLOP/cycle" \
      -o results/processed/roofline.png

--peak-gflops is a PLACEHOLDER compute roof until we measure/calculate it
(cores x GHz x FLOPs/cycle; e.g. AVX2 FMA: 2 FMA units x 8 fp32 lanes x 2 = 32 FLOP/cycle/core).
"""
from __future__ import annotations

import argparse
import glob
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

REQUIRED = ["kernel", "precision", "M", "N", "threads", "median_ns", "gflops", "gbps"]


def load_results(patterns: list[str]) -> pd.DataFrame:
    files: list[str] = []
    for p in patterns:
        files.extend(sorted(glob.glob(p)) or [p])
    frames = []
    for f in files:
        df = pd.read_csv(f)
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            sys.exit(f"{f}: missing columns {missing}")
        df["source"] = Path(f).name
        frames.append(df)
    if not frames:
        sys.exit("no result CSVs found")
    df = pd.concat(frames, ignore_index=True)
    df["ai"] = df["gflops"] / df["gbps"]
    return df


def memory_roof(stream_csv: str, threads: int, override: float | None) -> float:
    if override:
        return override
    s = pd.read_csv(stream_csv)
    sel = s[s["threads"] == threads]
    if sel.empty:  # fall back to the closest thread count measured
        sel = s.iloc[(s["threads"] - threads).abs().argsort()[:1]]
    # latest measurement for that thread count
    return float(sel.iloc[-1]["triad_gbps"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", nargs="+", help="result CSV(s) or glob(s)")
    ap.add_argument("--stream", default="results/raw/stream.csv", help="STREAM CSV (triad_gbps column)")
    ap.add_argument("--bw-gbps", type=float, default=None, help="override memory roof (GB/s)")
    ap.add_argument("--peak-gflops", type=float, default=100.0,
                    help="compute roof in GFLOP/s (PLACEHOLDER until measured)")
    ap.add_argument("--peak-note", default="placeholder",
                    help="where the compute roof comes from, shown in the legend")
    ap.add_argument("--threads", type=int, default=1, help="which STREAM thread count to use as the roof")
    ap.add_argument("-o", "--out", default="results/processed/roofline.png")
    ap.add_argument("--title", default="GEMV Roofline (Team Bit Budget)")
    args = ap.parse_args()

    df = load_results(args.results)
    df = df[df["threads"] == args.threads] if (df["threads"] == args.threads).any() else df
    bw = memory_roof(args.stream, args.threads, args.bw_gbps)
    peak = args.peak_gflops
    ridge = peak / bw

    lo = min(df["ai"].min(), ridge) / 8
    hi = max(df["ai"].max(), ridge) * 8
    ai = np.logspace(np.log10(lo), np.log10(hi), 200)
    roof = np.minimum(peak, bw * ai)

    fig, ax = plt.subplots(figsize=(7, 5), dpi=130)
    ax.loglog(ai, roof, "k-", lw=2, label=f"Roofline: {bw:.1f} GB/s (STREAM Triad, {args.threads}T), "
                                          f"{peak:.0f} GFLOP/s ({args.peak_note})")
    ax.axvline(ridge, color="gray", ls=":", lw=1)
    ax.text(ridge, peak * 1.1, f"ridge {ridge:.2f} FLOP/B", ha="center", fontsize=8, color="gray")

    markers = {"fp32": "o", "fp16": "s", "int8": "^", "int4": "D", "nf4": "P", "mxfp4": "X"}
    for (prec, kernel), g in df.groupby(["precision", "kernel"]):
        ax.scatter(g["ai"], g["gflops"], marker=markers.get(prec, "o"), s=45, zorder=3,
                   label=f"{kernel} {prec}")
        for _, r in g.iterrows():
            ax.annotate(f"{int(r.M)}x{int(r.N)}", (r.ai, r.gflops), textcoords="offset points",
                        xytext=(5, -10), fontsize=7)

    ax.set_xlabel("Arithmetic intensity (FLOP / byte, compulsory-traffic model)")
    ax.set_ylabel("Performance (GFLOP/s)")
    ax.set_title(args.title)
    ax.grid(True, which="both", alpha=0.3)
    ax.set_ylim(top=peak * 3)  # room for the ridge label above the flat roof
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False)
    fig.tight_layout()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    print(f"[roofline] {len(df)} points, roof={bw:.2f} GB/s, peak={peak} GFLOP/s -> {out}")
    for _, r in df.iterrows():
        attain = min(peak, bw * r.ai)
        print(f"  {r.kernel:<11} {r.precision:<5} {int(r.M)}x{int(r.N):<6} AI={r.ai:.3f}  "
              f"{r.gflops:.3f} GFLOP/s  = {100 * r.gflops / attain:.0f}% of roof")


if __name__ == "__main__":
    main()
