#!/usr/bin/env python3
"""parse_csynth.py - turn Vitis HLS csynth reports into results/raw/synth.csv.

Discovers reports generically: any ``*csynth.xml`` / ``csynth.xml`` (and the
matching ``.rpt`` only as a fallback) under the paths you pass. Typical roots
are ``fpga/hls/`` (including each solution's ``syn/report/``) and
``results/raw/hls/``. Design names are not hard-coded, so NF4 / MXFP4 / new
solutions appear as soon as their reports exist.

Usage (from the repo root):

  # Default: scan fpga/hls and results/raw/hls, write results/raw/synth.csv
  python analysis/parse_csynth.py

  # Explicit roots or individual reports
  python analysis/parse_csynth.py fpga/hls results/raw/hls
  python analysis/parse_csynth.py path/to/int4_decode_csynth.xml -o results/raw/synth.csv

  # Optional manifest overlays format/stage/source_commit/notes (for plot_pareto)
  python analysis/parse_csynth.py --manifest results/raw/hls/manifest.csv

  # Preview only
  python analysis/parse_csynth.py analysis/test_data/fake_csynth --dry-run

Missing or malformed reports exit with a clear error. Do not point this at
FAKE fixtures when writing results/raw/synth.csv — those are test data only.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Core columns required for the hardware half of the comparison.
COLUMNS = [
    "design",
    "part",
    "target_clock_ns",
    "est_clock_ns",
    "timing_met",
    "latency_min",
    "latency_max",
    "II",
    "LUT",
    "FF",
    "DSP",
    "BRAM",
    "source_report",
    # Optional enrichment (empty when no manifest / unknown).
    "format",
    "stage",
    "source_commit",
    "notes",
]

DEFAULT_ROOTS = (Path("fpga/hls"), Path("results/raw/hls"))
MANIFEST_COLUMNS = ["xml", "format", "stage", "source_commit", "notes"]


def _text(root: ET.Element, path: str, src: Path, required: bool = True) -> str:
    text = root.findtext(path)
    if text is None or not text.strip():
        if required:
            raise ValueError(f"{src}: missing <{path}> (is this a csynth.xml?)")
        return ""
    return text.strip()


def _int_or_text(value: str) -> int | str:
    """Latency/II fields are '-' or 'undef' when HLS can't compute them."""
    try:
        return int(value)
    except ValueError:
        return value


def _max_loop_ii(root: ET.Element) -> int | str:
    """Achieved pipeline II: max over pipelined loops, else overall Interval-min."""
    loops = root.find("./PerformanceEstimates/SummaryOfLoopLatency")
    numeric: list[int] = []
    if loops is not None:
        for loop in loops:
            ii = loop.findtext("PipelineII")
            if ii and ii.strip() not in ("", "-"):
                parsed = _int_or_text(ii.strip())
                if isinstance(parsed, int):
                    numeric.append(parsed)
    if numeric:
        return max(numeric)
    interval = root.findtext(
        "./PerformanceEstimates/SummaryOfOverallLatency/Interval-min"
    )
    if interval and interval.strip() not in ("", "-"):
        return _int_or_text(interval.strip())
    return ""


def parse_xml_report(path: Path) -> dict:
    """Parse one Vitis HLS csynth.xml into a CSV row dict."""
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"{path}: malformed XML ({exc})") from exc

    res = root.find("./AreaEstimates/Resources")
    if res is None:
        raise ValueError(f"{path}: missing <AreaEstimates/Resources>")
    # Older Vitis versions call the DSP field DSP48E.
    dsp = res.findtext("DSP") or res.findtext("DSP48E")
    if dsp is None:
        raise ValueError(f"{path}: no DSP or DSP48E field")
    lut = res.findtext("LUT")
    ff = res.findtext("FF")
    bram = res.findtext("BRAM_18K")
    if lut is None or ff is None or bram is None:
        raise ValueError(f"{path}: Resources missing LUT/FF/BRAM_18K")

    target = float(_text(root, "./UserAssignments/TargetClockPeriod", path))
    est = float(
        _text(
            root,
            "./PerformanceEstimates/SummaryOfTimingAnalysis/EstimatedClockPeriod",
            path,
        )
    )
    lat = "./PerformanceEstimates/SummaryOfOverallLatency/"

    return {
        "design": _text(root, "./UserAssignments/TopModelName", path),
        "part": _text(root, "./UserAssignments/Part", path),
        "target_clock_ns": target,
        "est_clock_ns": est,
        "timing_met": est <= target,
        "latency_min": _int_or_text(_text(root, lat + "Best-caseLatency", path)),
        "latency_max": _int_or_text(_text(root, lat + "Worst-caseLatency", path)),
        "II": _max_loop_ii(root),
        "LUT": int(lut),
        "FF": int(ff),
        "DSP": int(dsp),
        "BRAM": int(bram),
        "source_report": path.as_posix(),
        "format": "",
        "stage": "",
        "source_commit": "",
        "notes": "",
    }


def parse_rpt_report(path: Path) -> dict:
    """Best-effort parse of a csynth.rpt when no XML is available."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if "== Vitis HLS Report" not in text and "Performance Estimates" not in text:
        raise ValueError(f"{path}: not a Vitis HLS csynth.rpt")

    def _m(pattern: str, label: str) -> str:
        match = re.search(pattern, text, re.MULTILINE)
        if not match:
            raise ValueError(f"{path}: could not find {label} in report")
        return match.group(1).strip()

    design = _m(r"== Vitis HLS Report for '([^']+)'", "design name")
    part = _m(r"\* Target device:\s+(\S+)", "target device")
    # Timing summary table: |ap_clk | 10.00 ns| 7.256 ns| ...
    timing = re.search(
        r"\|\s*ap_clk\s*\|\s*([0-9.]+)\s*ns\s*\|\s*([0-9.]+)\s*ns\s*\|",
        text,
    )
    if not timing:
        raise ValueError(f"{path}: could not parse timing summary")
    target = float(timing.group(1))
    est = float(timing.group(2))

    # Latency summary: | min | max | ... | interval min | interval max | ...
    lat = re.search(
        r"\|\s*([0-9]+|undef|-)\s*\|\s*([0-9]+|undef|-)\s*\|"
        r"[^|]*\|[^|]*\|\s*([0-9]+|undef|-)\s*\|",
        text[text.find("+ Latency:") :] if "+ Latency:" in text else text,
    )
    if not lat:
        raise ValueError(f"{path}: could not parse latency summary")
    latency_min = _int_or_text(lat.group(1))
    latency_max = _int_or_text(lat.group(2))

    # Loop II: first "achieved" column under Loop detail, else interval min.
    ii_match = re.search(
        r"\|\s*-\s+\S+\s+\|\s*[0-9]+\|\s*[0-9]+\|\s*[0-9]+\|\s*([0-9]+)\s*\|",
        text,
    )
    ii: int | str
    if ii_match:
        ii = int(ii_match.group(1))
    else:
        ii = _int_or_text(lat.group(3))

    util = re.search(
        r"\|\s*Total\s*\|\s*([0-9]+)\s*\|\s*([0-9]+)\s*\|\s*([0-9]+)\s*\|\s*([0-9]+)\s*\|",
        text,
    )
    if not util:
        raise ValueError(f"{path}: could not parse utilization Total row")

    return {
        "design": design,
        "part": part,
        "target_clock_ns": target,
        "est_clock_ns": est,
        "timing_met": est <= target,
        "latency_min": latency_min,
        "latency_max": latency_max,
        "II": ii,
        "LUT": int(util.group(4)),
        "FF": int(util.group(3)),
        "DSP": int(util.group(2)),
        "BRAM": int(util.group(1)),
        "source_report": path.as_posix(),
        "format": "",
        "stage": "",
        "source_commit": "",
        "notes": "",
    }


def parse_report(path: Path) -> dict:
    """Parse a csynth.xml or csynth.rpt report."""
    if not path.is_file():
        raise ValueError(f"{path} not found")
    suffix = path.name.lower()
    if suffix.endswith(".xml"):
        return parse_xml_report(path)
    if suffix.endswith(".rpt"):
        return parse_rpt_report(path)
    raise ValueError(f"{path}: expected a .xml or .rpt csynth report")


def is_csynth_xml(path: Path) -> bool:
    name = path.name.lower()
    return name == "csynth.xml" or name.endswith("_csynth.xml")


def is_csynth_rpt(path: Path) -> bool:
    name = path.name.lower()
    return name == "csynth.rpt" or name.endswith("_csynth.rpt")


def discover_reports(paths: list[Path]) -> list[Path]:
    """Find csynth reports under files/directories. Prefer XML over sibling .rpt."""
    found: list[Path] = []
    for raw in paths:
        path = raw
        if path.is_file():
            if is_csynth_xml(path) or is_csynth_rpt(path):
                found.append(path)
            else:
                raise ValueError(f"{path}: not a csynth.xml / csynth.rpt report")
            continue
        if not path.is_dir():
            raise ValueError(f"{path} not found")
        for p in sorted(path.rglob("*")):
            if p.is_file() and (is_csynth_xml(p) or is_csynth_rpt(p)):
                found.append(p)

    # Prefer XML when both XML and RPT describe the same stem in the same dir.
    by_key: dict[tuple[Path, str], Path] = {}
    for p in found:
        stem = p.name.lower().removesuffix(".xml").removesuffix(".rpt")
        key = (p.parent.resolve(), stem)
        prev = by_key.get(key)
        if prev is None or (is_csynth_xml(p) and not is_csynth_xml(prev)):
            by_key[key] = p
    return sorted(by_key.values(), key=lambda p: p.as_posix())


def dedupe_by_design(rows: list[dict]) -> list[dict]:
    """One row per design name. Prefer results/raw/, then syn/report/, then others."""

    def rank(row: dict) -> tuple[int, int, str]:
        src = row["source_report"].replace("\\", "/")
        if "/results/raw/" in src:
            pref = 0
        elif "/syn/report/" in src:
            pref = 1
        else:
            pref = 2
        # Prefer named <top>_csynth.xml over the short alias csynth.xml.
        name = Path(src).name.lower()
        named = 0 if name.endswith("_csynth.xml") or name.endswith("_csynth.rpt") else 1
        return (pref, named, src)

    best: dict[str, dict] = {}
    for row in rows:
        design = row["design"]
        if design not in best or rank(row) < rank(best[design]):
            best[design] = row
    return [best[k] for k in sorted(best)]


def read_manifest(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"{path}: manifest is empty")
    missing = [c for c in ("xml",) if c not in rows[0]]
    if missing:
        raise ValueError(
            f"{path}: manifest is missing column(s) {missing}; "
            f"expected at least xml (optional: {MANIFEST_COLUMNS[1:]})"
        )
    return rows


def apply_manifest(rows: list[dict], manifest_rows: list[dict]) -> list[dict]:
    """Overlay format/stage/commit/notes onto rows matched by source path or design."""
    by_path: dict[str, dict] = {}
    for m in manifest_rows:
        by_path[Path(m["xml"]).as_posix()] = m

    out = []
    for row in rows:
        src = Path(row["source_report"]).as_posix()
        m = by_path.get(src)
        if m is None:
            # Also match when manifest lists a copy under results/raw/hls/.
            for key, meta in by_path.items():
                if Path(key).name == Path(src).name:
                    m = meta
                    break
        if m:
            row = dict(row)
            row["format"] = m.get("format", "") or ""
            row["stage"] = m.get("stage", "") or ""
            row["source_commit"] = m.get("source_commit", "") or ""
            row["notes"] = m.get("notes", "") or ""
        out.append(row)
    return out


def write_csv(rows: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def summarize(r: dict) -> str:
    return (
        f"{r['design']:<16} LUT={r['LUT']:>5} FF={r['FF']:>5} "
        f"DSP={r['DSP']:>3} BRAM={r['BRAM']:>3} est={r['est_clock_ns']}ns "
        f"lat={r['latency_min']}/{r['latency_max']} II={r['II'] or '-'} "
        f"timing_met={r['timing_met']}"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Reports: Vitis HLS csynth.xml (preferred) or csynth.rpt under each "
        "solution's syn/report/ (or copies committed under results/raw/hls/).",
    )
    ap.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="report files and/or directories to scan (default: fpga/hls results/raw/hls)",
    )
    ap.add_argument(
        "--manifest",
        type=Path,
        help="optional CSV overlaying format, stage, source_commit, notes by report path",
    )
    ap.add_argument("--dry-run", action="store_true", help="print rows, write nothing")
    ap.add_argument(
        "-o",
        "--out",
        type=Path,
        default=Path("results/raw/synth.csv"),
        help="output CSV (default: results/raw/synth.csv)",
    )
    args = ap.parse_args(argv)

    roots = list(args.paths) if args.paths else list(DEFAULT_ROOTS)
    # If a default root is missing, skip it rather than failing (NF4 may not be merged yet).
    if not args.paths:
        missing = [p for p in roots if not p.exists()]
        roots = [p for p in roots if p.exists()]
        for p in missing:
            print(f"note: skipping missing default root {p}", file=sys.stderr)
        if not roots:
            print(
                "error: no report roots found; pass a path to fpga/hls or results/raw/hls",
                file=sys.stderr,
            )
            return 1

    try:
        if args.manifest:
            # Manifest mode: parse exactly the listed reports (rebuild from scratch).
            manifest_rows = read_manifest(args.manifest)
            report_paths = []
            for m in manifest_rows:
                p = Path(m["xml"])
                if not p.is_file():
                    raise ValueError(f"manifest entry not found: {p}")
                report_paths.append(p)
            rows = [parse_report(p) for p in report_paths]
            rows = apply_manifest(rows, manifest_rows)
        else:
            report_paths = discover_reports(roots)
            if not report_paths:
                raise ValueError(
                    "no csynth.xml / csynth.rpt reports found under "
                    + ", ".join(str(p) for p in roots)
                )
            rows = dedupe_by_design([parse_report(p) for p in report_paths])
    except (ET.ParseError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    # Refuse to write FAKE fixture numbers into the real results CSV.
    fake_rows = [
        r
        for r in rows
        if "FAKE" in str(r["design"]).upper()
        or "fake" in Path(r["source_report"]).as_posix().lower()
    ]
    if fake_rows and not args.dry_run and args.out.as_posix().startswith("results/"):
        print(
            "error: refusing to write FAKE test reports into "
            f"{args.out}; use --dry-run or a path outside results/",
            file=sys.stderr,
        )
        return 1

    for r in rows:
        print(summarize(r))
        if not r["timing_met"]:
            print(
                f"  WARNING: {r['design']} misses timing "
                f"({r['est_clock_ns']} ns > {r['target_clock_ns']} ns target); "
                "leave it out of cost plots",
                file=sys.stderr,
            )

    if args.dry_run:
        return 0
    write_csv(rows, args.out)
    print(f"wrote {len(rows)} row(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
