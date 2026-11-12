#!/usr/bin/env python3
"""perplexity.py - GPT-2 small perplexity on WikiText-2 test, per weight format.

Weight-only fake quantization: every transformer linear layer's weights are replaced by
their dequantized values (quantizers.py); embeddings and lm_head (tied to wte) stay FP32.
Compute runs in FP32 on CPU.

Evaluation follows the Hugging Face perplexity guide: the test split joined with "\\n\\n",
tokenized, and the first --max-tokens tokens scored with a sliding window (context
--ctx, stride --stride); each token is scored once.

Usage (from the repo root):
  python analysis/accuracy/perplexity.py                    # all configs
  python analysis/accuracy/perplexity.py --max-tokens 4096  # quick check
"""
from __future__ import annotations

import argparse
import csv
import math
import platform
import sys
import time
from datetime import date
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from quantizers import CONFIGS, bits_per_weight, quantize  # noqa: E402

COLUMNS = ["model", "format", "group", "bits_per_weight", "ppl", "nll", "tokens_scored",
           "max_tokens", "ctx", "stride", "dataset", "split", "data_revision", "model_revision",
           "quantized_layers", "compute_dtype", "torch", "seconds", "git_commit"]


@torch.no_grad()
def perplexity(model, ids: torch.Tensor, ctx: int, stride: int) -> tuple[float, int]:
    """Sliding-window NLL. Returns (mean NLL per token, tokens scored)."""
    n = ids.shape[1]
    nll_sum, scored, prev_end = 0.0, 0, 0
    for begin in range(0, n, stride):
        end = min(begin + ctx, n)
        trg_len = end - prev_end            # only score tokens not scored by the previous window
        x = ids[:, begin:end]
        labels = x.clone()
        labels[:, :-trg_len] = -100
        loss = model(x, labels=labels).loss  # mean over the (trg_len - shift) scored labels
        k = (labels[:, 1:] != -100).sum().item()
        nll_sum += loss.item() * k
        scored += k
        prev_end = end
        if end == n:
            break
    return nll_sum / scored, scored


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-tokens", type=int, default=65536, help="fixed subset: first N test tokens")
    ap.add_argument("--ctx", type=int, default=1024)
    ap.add_argument("--stride", type=int, default=512)
    ap.add_argument("--formats", nargs="*", default=None, help="subset of formats, e.g. int4 mxfp4")
    ap.add_argument("-o", "--out", type=Path, default=None)
    args = ap.parse_args(argv)
    out = args.out or Path(f"results/raw/ppl_gpt2_{date.today():%Y%m%d}.csv")

    torch.manual_seed(0)
    model, tok = common.load_gpt2()
    ids = tok(common.wikitext2("test"), return_tensors="pt").input_ids[:, :args.max_tokens]
    layers = common.linear_layers(model)
    original = {name: layer.weight.detach().clone() for name, layer in layers.items()}
    commit = common.git_commit()

    configs = [("fp32", 0)] + [c for c in CONFIGS if not args.formats or c[0] in args.formats]
    rows = []
    for fmt, g in configs:
        t0 = time.time()
        for name, layer in layers.items():
            W = original[name].T                                   # (out, in)
            W_hat = W if fmt == "fp32" else quantize(W, fmt, g)
            layer.weight.data.copy_(W_hat.T)
        nll, scored = perplexity(model, ids, args.ctx, args.stride)
        rows.append({
            "model": "gpt2", "format": fmt, "group": g,
            "bits_per_weight": 32.0 if fmt == "fp32" else bits_per_weight(fmt, g),
            "ppl": math.exp(nll), "nll": nll, "tokens_scored": scored,
            "max_tokens": ids.shape[1], "ctx": args.ctx, "stride": args.stride,
            "dataset": "wikitext-2-raw-v1", "split": "test",
            "data_revision": common.DATA_REVISION[:7], "model_revision": common.MODEL_REVISION[:7],
            "quantized_layers": "none" if fmt == "fp32" else f"{len(layers)} Conv1D (attn+mlp); wte/wpe/lm_head fp32",
            "compute_dtype": "fp32", "torch": torch.__version__,
            "seconds": round(time.time() - t0, 1), "git_commit": commit,
        })
        print(f"{fmt:<7} g={g:<3} ppl={math.exp(nll):8.3f}  ({rows[-1]['seconds']} s)", flush=True)

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {out}  ({platform.processor() or platform.machine()})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
