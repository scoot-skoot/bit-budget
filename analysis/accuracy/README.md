# Accuracy evaluation

Quantize real GPT-2 small weights to each 4-bit format and measure the error each one adds.
These numbers are the accuracy half of the accuracy-vs-hardware-cost chart.

| Format | What we implement (`quantizers.py`) | Reference |
|---|---|---|
| INT4 (sym) | `clamp(round(w/s), -8, 7)`, s = absmax/7 stored as FP16, per group (4 + 16/g b/w) | `cpu/decode/int4.hpp` |
| NF4 | nearest of the 16 NormalFloat values after dividing by the group's FP16 absmax (4 + 16/g b/w) | bitsandbytes codebook, `cpu/decode/nf4.hpp` |
| NF4 c=8 (`nf4_c8`) | same 4-bit index, decoded with the 8-bit ROM codebook `round(v*127)/127` | hardware decode ROM (assumption, confirm with David) |
| MXFP4 | E2M1 elements, shared E8M0 scale `2^(floor(log2 absmax) - 2)` per 32 (4.25 b/w); round to nearest, ties away from zero, saturate at 6 | OCP MX v1.0; microsoft/microxcaling |
| FP16 | weights cast to FP16 (no quantization; baseline) | D-001 |

Configs (`quantizers.CONFIGS`): spec defaults (INT4 g32, NF4 g64, MXFP4 g32) plus the matched
g=32 set (adds NF4 g32), each NF4 run both exact and c=8.

Groups run along the input dimension (the one a GEMV sums over). GPT-2 stores Conv1D weights
as (in, out), so they are transposed first. Embeddings and `lm_head` (tied to `wte`) are not
quantized.

## Scripts (run from the repo root)

    python analysis/accuracy/accuracy.py      # ~2 min  -> results/raw/accuracy_gpt2_<date>.csv
    python analysis/accuracy/perplexity.py    # ~30 min -> results/raw/ppl_gpt2_<date>.csv
    python analysis/plot_pareto.py            # -> results/processed/pareto_ppl_lut.png
    python -m unittest discover -s analysis/tests

Model and dataset revisions are pinned in `common.py`.

### `accuracy_gpt2_<date>.csv`
`model,layer,format,group,rel_err,mse,sqnr_db,out_rel_err,bits_per_weight,numel,act_tokens,git_commit`

- `rel_err` = ||W-Ŵ||/||W||, `mse` = mean (W-Ŵ)², `sqnr_db` = 10 log10(ΣW² / Σ(W-Ŵ)²)
- `out_rel_err` = ||XWᵀ - XŴᵀ|| / ||XWᵀ||, with X the layer's real inputs (cast to FP16) from the
  unquantized model on the first 1024 tokens of WikiText-2 validation.

### `ppl_gpt2_<date>.csv`
One row per config plus an FP32 reference. WikiText-2 raw test, joined with `"\n\n"`, first 65,536
tokens, context 1024, stride 512 (Hugging Face sliding-window method). Weight-only fake
quantization; compute in FP32 on CPU. Every setting is a column in the CSV.

## MXFP4 cross-check against microxcaling

The unit test compares `quantizers.mxfp4` with microxcaling's `_quantize_mx` bit for bit. It
runs only when a clone is available:

    git clone https://github.com/microsoft/microxcaling ../microxcaling
    MICROXCALING_DIR=../microxcaling python -m unittest discover -s analysis/tests

## Not done yet
- TinyLlama-1.1B / Qwen2.5-0.5B (stretch).
- Binary test-vector export for the HLS testbenches (format still to agree with David).
