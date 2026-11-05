#!/usr/bin/env python3
"""parse_csynth.py - turn Vitis HLS csynth.xml reports into results/raw/synth.csv.

The XML does not say which weight format or stage a design is, or which commit it was
built from, so that comes from a manifest (one row per report):

    results/raw/hls/manifest.csv
    xml,format,stage,source_commit,notes
    results/raw/hls/int4_decode_csynth.xml,int4,decode,a472876,g=32 two FP16 scales

Usage (from the repo root):
  # Rebuild synth.csv from scratch (the normal way; same input -> same output)
  python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv

  # Quick look at one report without touching any CSV
  python analysis/parse_csynth.py results/raw/hls/int4_decode_csynth.xml --format int4 --stage decode --dry-run

Reports are copied into results/raw/hls/<top>_csynth.xml by each design's run_hls.tcl.
Rows where the HLS clock estimate misses the target get timing_met=False and a warning;
plots should leave those out.
"""
from __future__ import annotations

import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

COLUMNS = [
    "design", "format", "stage", "source_commit", "hls_version", "part",
    "target_clock_ns", "clock_uncertainty_ns", "est_clock_ns", "fmax_est_mhz", "timing_met",
    "latency_best", "latency_worst", "interval_min", "loop_ii", "max_loop_ii",
    "LUT", "FF", "DSP", "BRAM_18K", "source_file", "notes",
]
MANIFEST_COLUMNS = ["xml", "format", "stage", "source_commit", "notes"]


def _text(root: ET.Element, path: str, src: Path, required: bool = True) -> str:
    text = root.findtext(path)
    if text is None or not text.strip():
        if required:
            raise ValueError(f"{src}: missing <{path}> (is this a csynth.xml?)")
        return ""
    return text.strip()


def _int(value: str) -> int | str:
    """Latency/II fields are '-' or 'undef' when HLS can't compute them; keep those as text."""
    try:
        return int(value)
    except ValueError:
        return value


def parse_report(path: Path, fmt: str, stage: str, commit: str = "", notes: str = "") -> dict:
    root = ET.parse(path).getroot()
    res = root.find("./AreaEstimates/Resources")
    if res is None:
        raise ValueError(f"{path}: missing <AreaEstimates/Resources>")
    # Older Vitis versions call the DSP field DSP48E.
    dsp = res.findtext("DSP") or res.findtext("DSP48E")
    if dsp is None:
        raise ValueError(f"{path}: no DSP or DSP48E field")

    target = float(_text(root, "./UserAssignments/TargetClockPeriod", path))
    est = float(_text(root, "./PerformanceEstimates/SummaryOfTimingAnalysis/EstimatedClockPeriod", path))
    lat = "./PerformanceEstimates/SummaryOfOverallLatency/"

    # One entry per top-level loop: name=achieved II (II is only reported for pipelined loops).
    loops = root.find("./PerformanceEstimates/SummaryOfLoopLatency")
    loop_ii = {}
    if loops is not None:
        for loop in loops:
            ii = loop.findtext("PipelineII")
            if ii and ii.strip() not in ("", "-"):
                loop_ii[loop.tag] = _int(ii.strip())
    numeric_ii = [v for v in loop_ii.values() if isinstance(v, int)]

    return {
        "design": _text(root, "./UserAssignments/TopModelName", path),
        "format": fmt,
        "stage": stage,
        "source_commit": commit,
        "hls_version": _text(root, "./ReportVersion/Version", path, required=False),
        "part": _text(root, "./UserAssignments/Part", path),
        "target_clock_ns": target,
        "clock_uncertainty_ns": _text(root, "./UserAssignments/ClockUncertainty", path, required=False),
        "est_clock_ns": est,
        "fmax_est_mhz": round(1000.0 / est, 2),
        "timing_met": est <= target,
        "latency_best": _int(_text(root, lat + "Best-caseLatency", path)),
        "latency_worst": _int(_text(root, lat + "Worst-caseLatency", path)),
        "interval_min": _int(_text(root, lat + "Interval-min", path)),
        "loop_ii": ";".join(f"{k}={v}" for k, v in loop_ii.items()),
        "max_loop_ii": max(numeric_ii) if numeric_ii else "",
        "LUT": int(res.findtext("LUT")),
        "FF": int(res.findtext("FF")),
        "DSP": int(dsp),
        "BRAM_18K": int(res.findtext("BRAM_18K")),
        "source_file": path.as_posix(),
        "notes": notes,
    }


def read_manifest(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"{path}: manifest is empty")
    missing = [c for c in ("xml", "format", "stage") if c not in rows[0]]
    if missing:
        raise ValueError(f"{path}: manifest is missing column(s) {missing}; expected {MANIFEST_COLUMNS}")
    return rows


def write_csv(rows: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def summarize(r: dict) -> str:
    return (f"{r['design']:<14} {r['format']:<6} {r['stage']:<9} LUT={r['LUT']:>5} FF={r['FF']:>5} "
            f"DSP={r['DSP']:>3} BRAM={r['BRAM_18K']:>3} est={r['est_clock_ns']}ns "
            f"lat={r['latency_worst']} II={r['max_loop_ii'] or '-'} timing_met={r['timing_met']}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("xml", nargs="*", type=Path, help="csynth.xml report(s) (single-report mode)")
    ap.add_argument("--manifest", type=Path, help="CSV listing every report; rebuilds --out from scratch")
    ap.add_argument("--format", help="weight format for single-report mode, e.g. fp16, int4, mxfp4")
    ap.add_argument("--stage", help="for single-report mode, e.g. baseline, decode, unit")
    ap.add_argument("--commit", default="", help="source commit for single-report mode")
    ap.add_argument("--dry-run", action="store_true", help="print rows, write nothing")
    ap.add_argument("-o", "--out", type=Path, default=Path("results/raw/synth.csv"))
    args = ap.parse_args(argv)

    if bool(args.manifest) == bool(args.xml):
        ap.error("give either --manifest or one or more xml files")

    try:
        if args.manifest:
            jobs = [(Path(m["xml"]), m["format"], m["stage"], m.get("source_commit", ""), m.get("notes", ""))
                    for m in read_manifest(args.manifest)]
        else:
            if not (args.format and args.stage):
                ap.error("--format and --stage are required with xml files")
            if not args.dry_run:
                ap.error("single-report mode only previews (--dry-run); add the report to the manifest to keep it")
            jobs = [(p, args.format, args.stage, args.commit, "") for p in args.xml]

        rows = []
        for path, fmt, stage, commit, notes in jobs:
            if not path.is_file():
                raise ValueError(f"{path} not found")
            rows.append(parse_report(path, fmt, stage, commit, notes))
    except (ET.ParseError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for r in rows:
        print(summarize(r))
        if not r["timing_met"]:
            print(f"  WARNING: {r['design']} misses timing ({r['est_clock_ns']} ns > "
                  f"{r['target_clock_ns']} ns target); leave it out of cost plots", file=sys.stderr)

    if args.dry_run:
        return 0
    write_csv(rows, args.out)
    print(f"wrote {len(rows)} row(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
