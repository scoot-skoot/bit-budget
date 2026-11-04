#!/usr/bin/env python3
"""parse_csynth.py - turn Vitis HLS csynth.xml reports into rows of results/raw/synth.csv.

One row per report. The XML does not know which weight format or stage a design is, so
pass those with --format and --stage (they apply to every file in that call).

Usage (from the repo root):
  python analysis/parse_csynth.py fpga/hls/fp16_mac/csynth.xml --format fp16 --stage baseline
  python analysis/parse_csynth.py results/raw/int4_decode_csynth.xml --format int4 --stage decode
  python analysis/parse_csynth.py a.xml b.xml --format int4 --stage decode -o results/raw/synth.csv

Appends to the output CSV, writing the header first if the file is new.
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

COLUMNS = [
    "timestamp", "git_commit", "design", "format", "stage", "part",
    "target_clock_ns", "est_clock_ns", "fmax_est_mhz", "timing_met",
    "latency_best", "latency_worst", "interval_min",
    "LUT", "FF", "DSP", "BRAM_18K", "source_file",
]


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def required(root: ET.Element, path: str, src: Path) -> str:
    text = root.findtext(path)
    if text is None or not text.strip():
        raise ValueError(f"{src}: missing <{path}> (is this a csynth.xml?)")
    return text.strip()


def parse_report(path: Path, fmt: str, stage: str, commit: str) -> dict:
    root = ET.parse(path).getroot()
    res = root.find("./AreaEstimates/Resources")
    if res is None:
        raise ValueError(f"{path}: missing <AreaEstimates/Resources>")
    # Older Vitis versions call the DSP field DSP48E.
    dsp = res.findtext("DSP") or res.findtext("DSP48E")
    if dsp is None:
        raise ValueError(f"{path}: no DSP or DSP48E field")

    target = float(required(root, "./UserAssignments/TargetClockPeriod", path))
    est = float(required(root, "./PerformanceEstimates/SummaryOfTimingAnalysis/EstimatedClockPeriod", path))
    lat = "./PerformanceEstimates/SummaryOfOverallLatency/"
    return {
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": commit,
        "design": required(root, "./UserAssignments/TopModelName", path),
        "format": fmt,
        "stage": stage,
        "part": required(root, "./UserAssignments/Part", path),
        "target_clock_ns": target,
        "est_clock_ns": est,
        "fmax_est_mhz": round(1000.0 / est, 2),
        "timing_met": est <= target,
        "latency_best": required(root, lat + "Best-caseLatency", path),
        "latency_worst": required(root, lat + "Worst-caseLatency", path),
        "interval_min": required(root, lat + "Interval-min", path),
        "LUT": res.findtext("LUT"),
        "FF": res.findtext("FF"),
        "DSP": dsp,
        "BRAM_18K": res.findtext("BRAM_18K"),
        "source_file": path.as_posix(),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("xml", nargs="+", type=Path, help="csynth.xml report(s)")
    ap.add_argument("--format", required=True, help="weight format, e.g. fp16, int4, mxfp4")
    ap.add_argument("--stage", required=True, help="e.g. baseline, decode, unit")
    ap.add_argument("--commit", default=None,
                    help="commit the report was built from (default: git rev-parse --short HEAD)")
    ap.add_argument("-o", "--out", type=Path, default=Path("results/raw/synth.csv"))
    args = ap.parse_args()

    commit = args.commit or git_commit()
    rows = []
    for path in args.xml:
        if not path.is_file():
            print(f"error: {path} not found", file=sys.stderr)
            return 1
        try:
            rows.append(parse_report(path, args.format, args.stage, commit))
        except (ET.ParseError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    new_file = not args.out.exists()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)

    for r in rows:
        print(f"{r['design']:<14} {r['format']:<6} {r['stage']:<9} LUT={r['LUT']:>5} FF={r['FF']:>5} "
              f"DSP={r['DSP']:>3} BRAM={r['BRAM_18K']:>3} est={r['est_clock_ns']}ns "
              f"lat={r['latency_worst']} timing_met={r['timing_met']}")
    print(f"appended {len(rows)} row(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
