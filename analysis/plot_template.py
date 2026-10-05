#!/usr/bin/env python3
"""plot_template.py - starter for turning ANY results CSV into a labeled PNG.

Partner task (due Fri Oct 9): copy/extend this into the project's standard plot script.
Rules: axes labeled WITH UNITS, legend, title, saved by script only (never hand-edited).

Usage:
  python analysis/plot_template.py --fake                       # makes fake data and plots it
  python analysis/plot_template.py results/raw/gemv_x.csv \
      --x M --y gflops --group precision -o results/processed/my_plot.png
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

UNITS = {  # TODO(partner): extend as new columns appear
    "M": "rows (output features)", "N": "cols (input features)",
    "median_ns": "ns", "gflops": "GFLOP/s", "gbps": "GB/s", "threads": "threads",
}


def fake_data() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    rows = []
    for prec, bpw in [("fp32", 4), ("fp16", 2)]:
        for m in [256, 512, 768, 1024, 2048, 3072]:
            gbps = 10 + rng.normal(0, 0.5)
            rows.append({"precision": prec, "M": m, "N": 768, "gbps": gbps,
                         "gflops": gbps * 2 / bpw})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="?", help="input CSV")
    ap.add_argument("--fake", action="store_true", help="use generated fake data")
    ap.add_argument("--x", default="M")
    ap.add_argument("--y", default="gflops")
    ap.add_argument("--group", default="precision", help="one line per value of this column")
    ap.add_argument("-o", "--out", default="results/processed/template_plot.png")
    args = ap.parse_args()

    df = fake_data() if args.fake or not args.csv else pd.read_csv(args.csv)

    fig, ax = plt.subplots(figsize=(6, 4), dpi=130)
    for name, g in df.groupby(args.group):
        g = g.sort_values(args.x)
        ax.plot(g[args.x], g[args.y], marker="o", label=str(name))
    ax.set_xlabel(f"{args.x} ({UNITS.get(args.x, '?')})")
    ax.set_ylabel(f"{args.y} ({UNITS.get(args.y, '?')})")
    ax.set_title(f"{args.y} vs {args.x}" + ("  [FAKE DATA]" if args.fake or not args.csv else ""))
    ax.grid(alpha=0.3)
    ax.legend(title=args.group)
    fig.tight_layout()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out)
    print(f"saved {args.out}")


if __name__ == "__main__":
    main()
