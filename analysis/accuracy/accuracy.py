#!/usr/bin/env python3
"""accuracy.py - per-layer quantization error for every format on GPT-2 small.

For each linear layer (48 in GPT-2 small) and each config in quantizers.CONFIGS, reports:
  rel_err      ||W - W_hat||_F / ||W||_F
  mse          mean((W - W_hat)^2)
  sqnr_db      10 log10(sum W^2 / sum (W - W_hat)^2)
  out_rel_err  ||X W^T - X W_hat^T||_F / ||X W^T||_F, X = the layer's real FP16 inputs
               from the unquantized model on WikiText-2 validation text

Usage (from the repo root):
  python analysis/accuracy/accuracy.py                 # writes results/raw/accuracy_gpt2_<date>.csv
  python analysis/accuracy/accuracy.py --tokens 256    # quicker check
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from datetime import date
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from quantizers import CONFIGS, bits_per_weight, quantize  # noqa: E402

COLUMNS = ["model", "layer", "format", "group", "rel_err", "mse", "sqnr_db", "out_rel_err",
           "bits_per_weight", "numel", "act_tokens", "git_commit"]


@torch.no_grad()
def capture_inputs(model, tok, layers: dict, n_tokens: int) -> dict[str, torch.Tensor]:
    """One forward pass on the first n_tokens of WikiText-2 validation; keep each layer's input."""
    ids = tok(common.wikitext2("validation"), return_tensors="pt").input_ids[:, :n_tokens]
    acts, hooks = {}, []
    for name, layer in layers.items():
        def hook(_m, inp, _out, name=name):
            # D-001: activations are FP16
            acts[name] = inp[0].reshape(-1, inp[0].shape[-1]).half().float()
        hooks.append(layer.register_forward_hook(hook))
    model(ids)
    for h in hooks:
        h.remove()
    return acts


def errors(W: torch.Tensor, W_hat: torch.Tensor, X: torch.Tensor) -> dict:
    W, W_hat = W.double(), W_hat.double()
    diff = W - W_hat
    noise = diff.pow(2).sum().item()
    signal = W.pow(2).sum().item()
    Y = X.double() @ W.T
    Y_hat = X.double() @ W_hat.T
    return {
        "rel_err": math.sqrt(noise / signal),
        "mse": noise / W.numel(),
        "sqnr_db": 10 * math.log10(signal / noise) if noise > 0 else float("inf"),
        "out_rel_err": (torch.linalg.norm(Y - Y_hat) / torch.linalg.norm(Y)).item(),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tokens", type=int, default=1024, help="activation tokens per layer (max 1024)")
    ap.add_argument("-o", "--out", type=Path, default=None)
    args = ap.parse_args(argv)
    if not 1 <= args.tokens <= 1024:
        ap.error("--tokens must be 1..1024 (GPT-2 context length)")
    out = args.out or Path(f"results/raw/accuracy_gpt2_{date.today():%Y%m%d}.csv")

    torch.manual_seed(0)
    model, tok = common.load_gpt2()
    layers = common.linear_layers(model)
    acts = capture_inputs(model, tok, layers, args.tokens)
    commit = common.git_commit()

    rows = []
    for name, layer in layers.items():
        W = common.weight_out_in(layer)
        X = acts[name]
        for fmt, g in CONFIGS:
            e = errors(W, quantize(W, fmt, g), X)
            rows.append({"model": "gpt2", "layer": name, "format": fmt, "group": g, **e,
                         "bits_per_weight": bits_per_weight(fmt, g), "numel": W.numel(),
                         "act_tokens": X.shape[0], "git_commit": commit})
        print(f"{name:<28} done", flush=True)

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {out}")

    # Whole-model summary: error energy summed over layers (each weight counts once).
    print(f"\n{'format':<8}{'g':>4}{'b/w':>7}{'rel_err':>10}{'mse':>12}{'sqnr_db':>9}{'out_rel_err(mean)':>19}")
    for fmt, g in CONFIGS:
        sel = [r for r in rows if r["format"] == fmt and r["group"] == g]
        n = sum(r["numel"] for r in sel)
        mse = sum(r["mse"] * r["numel"] for r in sel) / n
        sig = sum(r["mse"] * r["numel"] / r["rel_err"] ** 2 for r in sel if r["rel_err"] > 0) / n
        rel = math.sqrt(mse / sig) if sig else 0.0
        out_err = sum(r["out_rel_err"] for r in sel) / len(sel)
        print(f"{fmt:<8}{g:>4}{bits_per_weight(fmt, g):>7.2f}{rel:>10.4f}{mse:>12.3e}"
              f"{10 * math.log10(1 / rel ** 2) if rel else float('inf'):>9.2f}{out_err:>19.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
