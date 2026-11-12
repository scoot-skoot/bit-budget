"""Shared setup for accuracy.py and perplexity.py: pinned model/data versions and layer list."""
from __future__ import annotations

import subprocess

import pandas as pd
import torch
from huggingface_hub import hf_hub_download
from transformers import GPT2LMHeadModel, GPT2TokenizerFast
from transformers.pytorch_utils import Conv1D

# Pinned so reruns load the same weights and text.
MODEL_ID = "gpt2"
MODEL_REVISION = "607a30d783dfa663caf39e06633721c8d4cfcd7e"
DATA_ID = "Salesforce/wikitext"
DATA_REVISION = "b08601e04326c79dfdd32d625aee71d232d685c3"


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def load_gpt2():
    model = GPT2LMHeadModel.from_pretrained(MODEL_ID, revision=MODEL_REVISION, torch_dtype=torch.float32)
    tok = GPT2TokenizerFast.from_pretrained(MODEL_ID, revision=MODEL_REVISION)
    model.eval()
    return model, tok


def wikitext2(split: str) -> str:
    """WikiText-2 raw text joined the standard way (Hugging Face perplexity guide)."""
    path = hf_hub_download(DATA_ID, f"wikitext-2-raw-v1/{split}-00000-of-00001.parquet",
                           repo_type="dataset", revision=DATA_REVISION)
    return "\n\n".join(pd.read_parquet(path)["text"])


def linear_layers(model) -> dict[str, Conv1D]:
    """Every linear layer in the transformer blocks.

    GPT-2 uses Conv1D (weight stored as (in, out)), not nn.Linear, so filtering on
    nn.Linear would only find lm_head. Embeddings and lm_head (tied to wte) stay FP32.
    """
    return {name: m for name, m in model.named_modules() if isinstance(m, Conv1D)}


def weight_out_in(layer: Conv1D) -> torch.Tensor:
    """Conv1D weight as (out_features, in_features), so groups run along the input dim."""
    return layer.weight.detach().T.contiguous()
