"""Tests for analysis/parse_csynth.py. Run from the repo root:
    python -m unittest discover -s analysis/tests
"""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))

import parse_csynth as pc  # noqa: E402

HLS = ROOT / "results" / "raw" / "hls"

MINIMAL_XML = """<profile>
  <ReportVersion><Version>2026.1</Version></ReportVersion>
  <UserAssignments><Part>xc7z020-clg400-1</Part><TopModelName>toy</TopModelName>
    <TargetClockPeriod>10.00</TargetClockPeriod><ClockUncertainty>2.70</ClockUncertainty></UserAssignments>
  <PerformanceEstimates>
    <SummaryOfTimingAnalysis><EstimatedClockPeriod>12.5</EstimatedClockPeriod></SummaryOfTimingAnalysis>
    <SummaryOfOverallLatency><Best-caseLatency>undef</Best-caseLatency><Worst-caseLatency>undef</Worst-caseLatency>
      <Interval-min>undef</Interval-min></SummaryOfOverallLatency>
    <SummaryOfLoopLatency><a><PipelineII>3</PipelineII></a><b><PipelineII>-</PipelineII></b></SummaryOfLoopLatency>
  </PerformanceEstimates>
  <AreaEstimates><Resources><BRAM_18K>1</BRAM_18K><DSP48E>2</DSP48E><FF>3</FF><LUT>4</LUT></Resources></AreaEstimates>
</profile>"""


class ParseReportTest(unittest.TestCase):
    def test_int4_decode_report(self):
        r = pc.parse_report(HLS / "int4_decode_csynth.xml", "int4", "decode", "a472876")
        self.assertEqual(r["design"], "int4_decode")
        self.assertEqual((r["LUT"], r["FF"], r["DSP"], r["BRAM_18K"]), (225, 364, 2, 0))
        self.assertEqual(r["target_clock_ns"], 10.0)
        self.assertTrue(r["timing_met"])
        self.assertEqual(r["loop_ii"], "decode_loop=1")
        self.assertEqual(r["max_loop_ii"], 1)

    def test_timing_miss_is_flagged(self):
        r = pc.parse_report(HLS / "gemv_fp16_csynth.xml", "fp16", "baseline")
        self.assertFalse(r["timing_met"])
        self.assertGreater(r["est_clock_ns"], r["target_clock_ns"])

    def test_old_dsp48e_name_undef_latency_and_unpipelined_loop(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "toy.xml"
            p.write_text(MINIMAL_XML)
            r = pc.parse_report(p, "x", "y")
        self.assertEqual(r["DSP"], 2)
        self.assertEqual(r["latency_worst"], "undef")
        self.assertEqual(r["loop_ii"], "a=3")
        self.assertFalse(r["timing_met"])

    def test_not_a_report(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.xml"
            p.write_text("<profile/>")
            with self.assertRaises(ValueError):
                pc.parse_report(p, "x", "y")


class ManifestTest(unittest.TestCase):
    def test_rebuild_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "synth.csv"
            argv = ["--manifest", str(HLS / "manifest.csv"), "-o", str(out)]
            import os
            cwd = os.getcwd()
            os.chdir(ROOT)
            try:
                self.assertEqual(pc.main(argv), 0)
                first = out.read_text()
                self.assertEqual(pc.main(argv), 0)
                self.assertEqual(out.read_text(), first)  # rebuild, not append
            finally:
                os.chdir(cwd)
            with out.open() as f:
                rows = list(csv.DictReader(f))
        self.assertEqual(list(rows[0].keys()), pc.COLUMNS)
        self.assertEqual(len(rows), len(pc.read_manifest(HLS / "manifest.csv")))


if __name__ == "__main__":
    unittest.main()
