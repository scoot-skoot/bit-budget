"""Tests for analysis/parse_csynth.py. Run from the repo root:
    python3 -m unittest discover -s analysis/tests -p 'test_parse_csynth.py'
"""
from __future__ import annotations

import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

import parse_csynth as pc  # noqa: E402

FAKE = ROOT / "analysis" / "test_data" / "fake_csynth"
FAKE_DECODE = FAKE / "proj_FAKE" / "solution1" / "syn" / "report" / "FAKE_decode_csynth.xml"
FAKE_MISS = FAKE / "standalone" / "FAKE_miss_timing_csynth.xml"
FAKE_DSP = FAKE / "standalone" / "FAKE_dsp48e_csynth.xml"
FAKE_RPT = FAKE / "standalone" / "FAKE_rpt_only_csynth.rpt"


class ParseReportTest(unittest.TestCase):
    def test_fake_decode_xml(self):
        r = pc.parse_report(FAKE_DECODE)
        self.assertEqual(r["design"], "FAKE_decode")
        self.assertEqual(r["part"], "xc7z020-clg400-1")
        self.assertEqual(r["target_clock_ns"], 10.0)
        self.assertEqual(r["est_clock_ns"], 6.5)
        self.assertTrue(r["timing_met"])
        self.assertEqual((r["latency_min"], r["latency_max"]), (80, 88))
        self.assertEqual(r["II"], 1)
        self.assertEqual((r["LUT"], r["FF"], r["DSP"], r["BRAM"]), (200, 100, 2, 0))
        self.assertEqual(r["source_report"], FAKE_DECODE.as_posix())

    def test_timing_miss_is_flagged(self):
        r = pc.parse_report(FAKE_MISS)
        self.assertEqual(r["design"], "FAKE_miss_timing")
        self.assertFalse(r["timing_met"])
        self.assertGreater(r["est_clock_ns"], r["target_clock_ns"])

    def test_old_dsp48e_name_and_undef_latency(self):
        r = pc.parse_report(FAKE_DSP)
        self.assertEqual(r["DSP"], 2)
        self.assertEqual(r["latency_min"], "undef")
        self.assertEqual(r["latency_max"], "undef")
        self.assertEqual(r["II"], 3)
        self.assertTrue(r["timing_met"])

    def test_rpt_fallback(self):
        r = pc.parse_report(FAKE_RPT)
        self.assertEqual(r["design"], "FAKE_rpt_only")
        self.assertEqual(r["part"], "xc7z020-clg400-1")
        self.assertEqual(r["est_clock_ns"], 7.0)
        self.assertTrue(r["timing_met"])
        self.assertEqual((r["latency_min"], r["latency_max"]), (40, 40))
        self.assertEqual(r["II"], 2)
        self.assertEqual((r["LUT"], r["FF"], r["DSP"], r["BRAM"]), (75, 50, 1, 0))

    def test_not_a_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.xml"
            p.write_text("<profile/>", encoding="utf-8")
            with self.assertRaises(ValueError):
                pc.parse_report(p)


class DiscoverTest(unittest.TestCase):
    def test_discovers_syn_report_and_standalone(self):
        paths = pc.discover_reports([FAKE])
        names = {p.name for p in paths}
        self.assertIn("FAKE_decode_csynth.xml", names)
        self.assertIn("FAKE_miss_timing_csynth.xml", names)
        self.assertIn("FAKE_dsp48e_csynth.xml", names)
        self.assertIn("FAKE_rpt_only_csynth.rpt", names)
        # No hard-coded design list: anything under syn/report/ is found.
        self.assertTrue(any("syn/report" in p.as_posix() for p in paths))

    def test_cli_on_fixtures_writes_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "synth.csv"
            argv = [str(FAKE), "-o", str(out)]
            cwd = os.getcwd()
            os.chdir(ROOT)
            try:
                self.assertEqual(pc.main(argv), 0)
            finally:
                os.chdir(cwd)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(list(rows[0].keys()), pc.COLUMNS)
        designs = {r["design"] for r in rows}
        self.assertEqual(
            designs,
            {"FAKE_decode", "FAKE_miss_timing", "FAKE_dsp48e", "FAKE_rpt_only"},
        )
        # timing_met round-trips as a CSV string
        miss = next(r for r in rows if r["design"] == "FAKE_miss_timing")
        self.assertEqual(miss["timing_met"], "False")

    def test_refuses_fake_into_results(self):
        cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            # Point -o at a results/ path; should refuse FAKE inputs.
            rc = pc.main([str(FAKE), "-o", "results/raw/synth_FAKE_should_not_exist.csv"])
        finally:
            os.chdir(cwd)
        self.assertEqual(rc, 1)
        self.assertFalse(
            (ROOT / "results" / "raw" / "synth_FAKE_should_not_exist.csv").exists()
        )

    def test_missing_report_errors(self):
        cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            rc = pc.main(["/no/such/csynth.xml"])
        finally:
            os.chdir(cwd)
        self.assertEqual(rc, 1)

    def test_malformed_report_errors(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "broken_csynth.xml"
            bad.write_text("<profile><unclosed>", encoding="utf-8")
            cwd = os.getcwd()
            os.chdir(ROOT)
            try:
                rc = pc.main([str(bad), "--dry-run"])
            finally:
                os.chdir(cwd)
        self.assertEqual(rc, 1)


class ManifestTest(unittest.TestCase):
    def test_manifest_overlay(self):
        with tempfile.TemporaryDirectory() as d:
            man = Path(d) / "manifest.csv"
            out = Path(d) / "synth.csv"
            man.write_text(
                "xml,format,stage,source_commit,notes\n"
                f"{FAKE_DECODE.as_posix()},int4,decode,deadbeef,FAKE overlay\n",
                encoding="utf-8",
            )
            cwd = os.getcwd()
            os.chdir(ROOT)
            try:
                self.assertEqual(pc.main(["--manifest", str(man), "-o", str(out)]), 0)
            finally:
                os.chdir(cwd)
            with out.open(encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["format"], "int4")
        self.assertEqual(rows[0]["stage"], "decode")
        self.assertEqual(rows[0]["source_commit"], "deadbeef")
        self.assertEqual(rows[0]["notes"], "FAKE overlay")


if __name__ == "__main__":
    unittest.main()
