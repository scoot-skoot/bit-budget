#!/usr/bin/env python3
"""plot_gemv.py - turn GEMV benchmark CSVs into one summary PNG.

Setup (once):
  pip install pandas matplotlib

Run from the repo root:
  python analysis/plot_gemv.py results/raw/gemv_fp32_768_wsl2_day1.csv
  python analysis/plot_gemv.py analysis/test_data/fake_gemv.csv --out results/processed/gemv_fake.png
  python analysis/plot_gemv.py results/raw/a.csv results/raw/b.csv      # several files, one chart

Output: a PNG (default results/processed/gemv_summary.png) with two bar charts
side by side, median time per call (us) and throughput (GFLOP/s), plus a
summary table printed to the terminal.

Input: CSVs in the harness format
  timestamp,kernel,precision,M,N,threads,median_ns,min_ns,max_ns,gflops,gbps
Rows are grouped by kernel, precision and matrix size (M x N). If a group has
several rows, the bar shows the median of them. An optional "machine" column
is added to the title when present.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to a file, no window needed
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

# Columns this script needs, spelled exactly as in the harness CSV header.
REQUIRED = ["kernel", "precision", "M", "N", "median_ns", "gflops"]
GROUP = ["kernel", "precision", "M", "N"]
BAR_COLOR = "#2a78d6"


def load(paths: list[str]) -> pd.DataFrame:
    """Read every CSV, check its columns, and stack them into one table."""
    frames = []
    for p in paths:
        if not Path(p).is_file():
            sys.exit(f"error: file not found: {p}")
        try:
            df = pd.read_csv(p)
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as e:
            sys.exit(f"error: could not read {p} as CSV: {e}")
        missing = [c for c in REQUIRED if c not in df.columns]
        if missing:
            sys.exit(f"error: {p} is missing column(s) {missing}\n"
                     f"       columns found: {list(df.columns)}")
        if df.empty:
            sys.exit(f"error: {p} has a header but no data rows")
        for c in ["M", "N", "median_ns", "gflops"]:
            if not pd.api.types.is_numeric_dtype(df[c]):
                sys.exit(f"error: {p}: column '{c}' contains non-numeric values")
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (kernel, precision, M, N): median time in us, median GFLOP/s, row count."""
    s = df.groupby(GROUP, as_index=False).agg(
        runs=("median_ns", "size"),
        median_us=("median_ns", "median"),
        gflops=("gflops", "median"),
    )
    s["median_us"] = s["median_us"] / 1000.0  # ns -> us
    return s.sort_values(["M", "N", "kernel", "precision"]).reset_index(drop=True)


def make_title(df: pd.DataFrame) -> str:
    title = "GEMV summary"
    if "machine" in df.columns:
        machines = sorted(df["machine"].dropna().astype(str).unique())
        if machines:
            title += " - " + ", ".join(machines)
    if df["kernel"].astype(str).str.contains("FAKE").any():
        title += "  [includes FAKE data]"
    return title


def plot(s: pd.DataFrame, title: str, out: Path) -> None:
    # Bar label: precision and size, plus the kernel when there is more than one to tell apart.
    show_kernel = s["kernel"].nunique() > 1
    labels = [(f"{r.kernel}\n" if show_kernel else "") + f"{r.precision}\n{r.M}x{r.N}"
              for r in s.itertuples()]

    fig, axes = plt.subplots(1, 2, figsize=(max(8, 1.6 * len(s) + 4), 4.5), dpi=130)
    panels = [("median_us", "Median time per call (µs)", "Time per call (lower is better)"),
              ("gflops", "Throughput (GFLOP/s)", "Throughput (higher is better)")]
    for ax, (col, ylabel, subtitle) in zip(axes, panels):
        bars = ax.bar(labels, s[col], color=BAR_COLOR, width=0.6)
        ax.bar_label(bars, fmt="%.4g", padding=3, fontsize=8)
        ax.set_xlabel("Precision and matrix size (M x N)")
        ax.set_ylabel(ylabel)
        ax.set_title(subtitle, fontsize=10)
        ax.margins(y=0.12)  # headroom for the value labels
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)
    fig.suptitle(title)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)


def main() -> None:
    ap = argparse.ArgumentParser(description="Plot GEMV benchmark CSVs as one summary PNG.")
    ap.add_argument("csv", nargs="+", help="one or more result CSVs")
    ap.add_argument("-o", "--out", default="results/processed/gemv_summary.png", help="output PNG path")
    args = ap.parse_args()

    df = load(args.csv)
    s = summarize(df)
    out = Path(args.out)
    plot(s, make_title(df), out)

    print(s.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print(f"saved {out}")


if __name__ == "__main__":
    main()
