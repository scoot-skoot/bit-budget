"""Round-to-nearest fake quantizers for INT4, NF4 and MXFP4.

Every function takes a weight matrix W of shape (out_features, in_features) and returns
W_hat, the dequantized weights, same shape and dtype float32. Groups (blocks) run along
the input dimension, which is the dimension a GEMV sums over and the one the HLS decoders
share a scale across.

Bit layouts match the C++ references in cpu/decode/ (int4.hpp, nf4.hpp, mxfp4.hpp).
"""
from __future__ import annotations

import torch

# NF4 codebook from bitsandbytes get_4bit_type("nf4"); same values as cpu/decode/nf4.hpp.
NF4_CODEBOOK = torch.tensor([
    -1.0, -0.6961928009986877, -0.5250730514526367, -0.39491748809814453,
    -0.28444138169288635, -0.18477343022823334, -0.09105003625154495, 0.0,
    0.07958029955625534, 0.16093020141124725, 0.24611230194568634, 0.33791524171829224,
    0.44070982933044434, 0.5626170039176941, 0.7229568362236023, 1.0,
], dtype=torch.float32)

# E2M1 magnitudes; same table as cpu/decode/mxfp4.hpp.
E2M1_VALUES = torch.tensor([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0])
E2M1_EMAX = 2          # largest E2M1 exponent: 6 = 1.5 * 2^2
E8M0_EMAX = 127        # E8M0 scale exponent range is [-127, 127]


def _groups(W: torch.Tensor, g: int) -> torch.Tensor:
    out, inp = W.shape
    if inp % g:
        raise ValueError(f"in_features={inp} is not a multiple of group size {g}")
    return W.float().reshape(out, inp // g, g)


def _safe(scale: torch.Tensor) -> torch.Tensor:
    """All-zero groups have scale 0; divide by 1 instead (they decode to 0 either way)."""
    return torch.where(scale == 0, torch.ones_like(scale), scale)


def fp16(W: torch.Tensor, g: int = 0) -> torch.Tensor:
    """FP16 weights: the no-quantization baseline (D-001)."""
    return W.half().float()


def int4(W: torch.Tensor, g: int = 32) -> torch.Tensor:
    """Symmetric INT4: q = clamp(round(w / s), -8, 7), s = absmax / 7 stored as FP16."""
    Wg = _groups(W, g)
    scale = (Wg.abs().amax(dim=-1, keepdim=True) / 7).half().float()
    q = torch.clamp(torch.round(Wg / _safe(scale)), -8, 7)
    return (q * scale).reshape(W.shape)


def nf4_codebook(c: int | None = None) -> torch.Tensor:
    """Exact codebook, or the hardware ROM's c-bit fixed-point version.

    Assumption until confirmed with David: the ROM stores symmetric signed fixed point,
    round(v * (2^(c-1) - 1)), so +/-1.0 stay exact (c=8 -> multiples of 1/127).
    """
    if c is None:
        return NF4_CODEBOOK.clone()
    levels = 2 ** (c - 1) - 1
    return torch.round(NF4_CODEBOOK * levels) / levels


def nf4(W: torch.Tensor, g: int = 64, c: int | None = None) -> torch.Tensor:
    """NF4: absmax-normalize each group (FP16 absmax), pick the nearest codebook entry.

    Nearest is chosen against the exact codebook (that is what the stored 4-bit index
    means); the decode then uses the c-bit ROM values when c is given.
    """
    Wg = _groups(W, g)
    absmax = Wg.abs().amax(dim=-1, keepdim=True).half().float()
    x = Wg / _safe(absmax)
    idx = (x.unsqueeze(-1) - NF4_CODEBOOK).abs().argmin(dim=-1)
    return (nf4_codebook(c)[idx] * absmax).reshape(W.shape)


def nf4_c8(W: torch.Tensor, g: int = 64) -> torch.Tensor:
    return nf4(W, g, c=8)


def _round_e2m1(x: torch.Tensor) -> torch.Tensor:
    """Round to the nearest E2M1 value, ties away from zero, saturating at +/-6.

    Same rule as microxcaling's _quantize_elemwise_core(round="nearest") for fp4_e2m1:
    step is 0.5 below 2, 1 in [2, 4), 2 from 4 up.
    """
    a = x.abs()
    exp = torch.floor(torch.log2(a + (a == 0).float())).clamp(min=0)
    step = 2.0 ** (exp - 1)
    q = torch.floor(a / step + 0.5) * step
    return torch.sign(x) * q.clamp(max=6.0)


def mxfp4(W: torch.Tensor, g: int = 32) -> torch.Tensor:
    """MXFP4 (OCP MX v1.0): E2M1 elements, shared E8M0 scale 2^(floor(log2(absmax)) - 2)."""
    Wg = _groups(W, g)
    amax = Wg.abs().amax(dim=-1, keepdim=True)
    shared = torch.floor(torch.log2(torch.where(amax == 0, torch.ones_like(amax), amax))) - E2M1_EMAX
    shared = shared.clamp(-E8M0_EMAX, E8M0_EMAX)
    scale = 2.0 ** shared
    return (_round_e2m1(Wg / scale) * scale).reshape(W.shape)


# name -> (function, bits per weight including scales, as a function of group size)
FORMATS = {
    "fp16":   (fp16,   lambda g: 16.0),
    "int4":   (int4,   lambda g: 4 + 16 / g),    # FP16 scale per group
    "nf4":    (nf4,    lambda g: 4 + 16 / g),    # FP16 absmax per group
    "nf4_c8": (nf4_c8, lambda g: 4 + 16 / g),    # same storage; only the decode ROM differs
    "mxfp4":  (mxfp4,  lambda g: 4 + 8 / g),     # E8M0 scale per block
}

# Spec defaults (proposal 4.3) plus the matched g=32 set. (format, group); fp16 has no group.
CONFIGS = [
    ("fp16", 0),
    ("int4", 32),
    ("nf4", 64), ("nf4", 32),
    ("nf4_c8", 64), ("nf4_c8", 32),
    ("mxfp4", 32),
]


def quantize(W: torch.Tensor, fmt: str, g: int) -> torch.Tensor:
    fn, _ = FORMATS[fmt]
    return fn(W, g) if g else fn(W)


def bits_per_weight(fmt: str, g: int) -> float:
    return FORMATS[fmt][1](g)
