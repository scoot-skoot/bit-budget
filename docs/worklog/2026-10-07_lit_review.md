# 2026-10-07 — Literature review (David Ajao)

**Time:** ~2 h session (over block).
**Output:** `docs/lit_table.md`, 5 papers × 6 columns + gap paragraph + reading notes.

## What David did
- Read Samson et al. (FPL 2024) in full; identified the FPGA part (`xczu7ev`, ~$4k) and wrote all cells; revised after review (scope, area-estimation caveats, honest relation-to-us).
- Read Dotzel et al. (ICML 2024); wrote all cells; revised question, formats, and relation after review.
- Filled Roofline, Gope, and OCP MX rows from a prepared fact sheet, writing his own relation-to-us for each.
- Wrote the gap paragraph.

## Formatting notes
Transcribed from the team Google Doc with typo/format fixes only (e.g. NP4→NF4, FB16→FP16, AP0T4→APoT4); content unchanged.

## Open follow-ups
- Dotzel "Main result" cell still describes what the paper covers rather than its numbers (Table 10 MAC areas, Fig. 3 Pareto, SF4 vs NF4 accuracy).
- Gap paragraph: tighten sentence 1, say "we found no published…", and name the method (CPU Roofline + FPGA decode units on a small part).
