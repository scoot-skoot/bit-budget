"""Tests for analysis/accuracy/quantizers.py. Run from the repo root:
    python -m unittest discover -s analysis/tests

The microxcaling cross-check runs only when MICROXCALING_DIR points at a clone of
https://github.com/microsoft/microxcaling (it is skipped otherwise).
"""
import os
import re
import sys
import unittest
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis" / "accuracy"))

import quantizers as q  # noqa: E402


class Int4Test(unittest.TestCase):
    def test_exact_grid_round_trips(self):
        # A group whose values are already k * s (s = 7/7 = 1) comes back unchanged.
        W = torch.arange(-7, 25, dtype=torch.float32).clamp(-7, 7).reshape(1, 32)
        self.assertTrue(torch.equal(q.int4(W, 32), W))

    def test_levels_and_zero_group(self):
        W = torch.randn(4, 64)
        W[1] = 0
        W_hat = q.int4(W, 32)
        self.assertTrue(torch.equal(W_hat[1], torch.zeros(64)))
        scale = (W.reshape(4, 2, 32).abs().amax(-1, keepdim=True) / 7).half().float()
        levels = W_hat.reshape(4, 2, 32) / torch.where(scale == 0, torch.ones_like(scale), scale)
        self.assertTrue(torch.allclose(levels, levels.round(), atol=1e-4))
        self.assertLessEqual(levels.abs().max().item(), 7 + 1e-4)


class Nf4Test(unittest.TestCase):
    def test_codebook_matches_cpp_reference(self):
        hpp = (ROOT / "cpu" / "decode" / "nf4.hpp")
        if not hpp.exists():
            self.skipTest("cpu/decode/nf4.hpp not on this branch")
        vals = [float(v) for v in re.findall(r"-?\d+\.\d+(?=f)", hpp.read_text())]
        self.assertEqual(vals, q.NF4_CODEBOOK.tolist())

    def test_outputs_are_codebook_times_absmax(self):
        W = torch.randn(3, 128)
        W_hat = q.nf4(W, 64).reshape(3, 2, 64)
        absmax = W.reshape(3, 2, 64).abs().amax(-1, keepdim=True).half().float()
        codes = W_hat / absmax
        dist = (codes.unsqueeze(-1) - q.NF4_CODEBOOK).abs().min(-1).values
        self.assertLess(dist.max().item(), 1e-6)

    def test_c8_codebook(self):
        cb = q.nf4_codebook(8)
        self.assertTrue(torch.equal(cb * 127, (cb * 127).round()))
        self.assertEqual(cb[0].item(), -1.0)
        self.assertEqual(cb[-1].item(), 1.0)
        self.assertLess((cb - q.NF4_CODEBOOK).abs().max().item(), 0.5 / 127 + 1e-7)


class Mxfp4Test(unittest.TestCase):
    def test_e2m1_rounding(self):
        x = torch.tensor([0.2, 0.25, 0.3, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0, 7.0, 100.0, -2.5, -0.25])
        want = torch.tensor([0.0, 0.5, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 6.0, 6.0, -3.0, -0.5])
        self.assertTrue(torch.equal(q._round_e2m1(x), want))

    def test_block_scale(self):
        # absmax 6 -> shared exp floor(log2 6) - 2 = 0 -> scale 1, values on the E2M1 grid survive
        W = torch.cat([q.E2M1_VALUES, -q.E2M1_VALUES, q.E2M1_VALUES, -q.E2M1_VALUES]).reshape(1, 32)
        self.assertTrue(torch.equal(q.mxfp4(W, 32), W))
        # Doubling the block doubles the scale
        self.assertTrue(torch.equal(q.mxfp4(2 * W, 32), 2 * W))

    @unittest.skipUnless(os.environ.get("MICROXCALING_DIR"), "set MICROXCALING_DIR to cross-check")
    def test_matches_microxcaling(self):
        sys.path.insert(0, os.environ["MICROXCALING_DIR"])
        from mx.mx_ops import _quantize_mx
        torch.manual_seed(0)
        W = torch.randn(256, 768) * torch.rand(256, 1) * 0.2
        W[0, :32] = 0
        ref = _quantize_mx(W, 8, "fp4_e2m1", shared_exp_method="max", axes=[-1],
                           block_size=32, round="nearest")
        self.assertTrue(torch.equal(q.mxfp4(W, 32), ref))


class FormatsTest(unittest.TestCase):
    def test_bits_per_weight_match_spec(self):
        self.assertEqual(q.bits_per_weight("int4", 32), 4.5)
        self.assertEqual(q.bits_per_weight("nf4", 64), 4.25)
        self.assertEqual(q.bits_per_weight("mxfp4", 32), 4.25)

    def test_all_configs_run_and_shrink_error_order(self):
        torch.manual_seed(1)
        W = torch.randn(64, 256) * 0.05
        for fmt, g in q.CONFIGS:
            W_hat = q.quantize(W, fmt, g)
            self.assertEqual(W_hat.shape, W.shape)
            self.assertTrue(torch.isfinite(W_hat).all(), fmt)
        rel = lambda f, g: (torch.linalg.norm(W - q.quantize(W, f, g)) / torch.linalg.norm(W)).item()
        self.assertLess(rel("fp16", 0), rel("int4", 32))


if __name__ == "__main__":
    unittest.main()
