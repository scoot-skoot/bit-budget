# Experiment log — GPT-2 small accuracy and perplexity per 4-bit format

| Field | Value |
|---|---|
| Date / time (CT) | 2026-11-04, evening (accuracy ~1.5 min, then perplexity ~30 min) |
| Who ran it | Trey (scripts run through Claude Code) |
| Git commit | bbac40c-dirty (scripts were uncommitted; committed as aff90c4, identical code). The CSVs' `git_commit` column says bbac40c. Rerun after PR #17 merges so it says the merged commit. |
| Machine | TREY_LAPTOP, 13th Gen Intel Core i5-13420H (8 cores / 12 threads), 7.7 GB RAM, Windows 11 Home 10.0.26300 (native, not WSL) |
| Power / governor / turbo | AC power; Windows default power plan. Not relevant here: no timing is reported, only error and perplexity. |
| Build config | Python 3.13.14, torch 2.14.1+cpu, transformers 5.19.0, numpy 2.5.4. GPT-2 revision 607a30d, WikiText-2 revision b08601e (pinned in `analysis/accuracy/common.py`) |
| Command(s) | `python analysis/accuracy/accuracy.py` then `python analysis/accuracy/perplexity.py` |
| Output file(s) | `results/raw/accuracy_gpt2_20261104.csv`, `results/raw/ppl_gpt2_20261104.csv` |

## Question / hypothesis
How much error does each 4-bit format add to real LLM weights, and does that show up in perplexity?

Prediction (proposal H6, written before running): at matched group size g=32 with round-to-nearest, NF4 has ≥10% lower weight MSE than INT4 and MXFP4; MXFP4 is no better than INT4 (its power-of-two scale is coarser than INT4's FP16 scale); the perplexity ranking matches the MSE ranking.

## Settings
- Model: GPT-2 small. All 48 transformer linear layers (`c_attn`, `attn.c_proj`, `c_fc`, `mlp.c_proj` × 12 blocks) quantized. Embeddings and `lm_head` (tied to `wte`) left FP32.
- Round-to-nearest only (no GPTQ/AWQ). Groups along the input dimension (Conv1D weights transposed first).
- Configs: FP16; INT4 g32; NF4 g64 and g32; NF4 with the 8-bit ROM codebook (`nf4_c8`) g64 and g32; MXFP4 g32.
- Output error: real layer inputs from the unquantized model, first 1024 tokens of WikiText-2 validation, cast to FP16 (D-001).
- Perplexity: WikiText-2 raw test joined with "\n\n", first 65,536 tokens, context 1024, stride 512 (65,535 tokens scored), FP32 compute on CPU.

## Results
Weight MSE is summed over all 48 layers (from `accuracy_gpt2_20261104.csv`); perplexity from `ppl_gpt2_20261104.csv`.

| Format | Group | Bits/weight | Weight MSE | SQNR (dB) | Mean output rel. error | Perplexity |
|---|---|---|---|---|---|---|
| FP32 | – | 32 | – | – | – | 26.187 |
| FP16 | – | 16 | 7.33e-10 | 73.67 | 0.0002 | 26.187 |
| NF4 | 32 | 4.5 | 1.328e-4 | 21.09 | 0.0808 | 27.990 |
| NF4 c=8 | 32 | 4.5 | 1.337e-4 | 21.06 | 0.0809 | 27.985 |
| NF4 | 64 | 4.25 | 1.514e-4 | 20.52 | 0.0863 | 28.190 |
| NF4 c=8 | 64 | 4.25 | 1.523e-4 | 20.50 | 0.0867 | 28.164 |
| INT4 | 32 | 4.5 | 1.754e-4 | 19.88 | 0.0944 | 28.750 |
| MXFP4 | 32 | 4.25 | 2.340e-4 | 18.63 | 0.1175 | 30.823 |

H6 checks at g=32:
- NF4 vs INT4: MSE 24% lower. NF4 vs MXFP4: 43% lower. **Holds** (≥10%).
- MXFP4 vs INT4: MXFP4 MSE is 33% higher. **Holds** (no better).
- Perplexity ranking NF4 < INT4 < MXFP4 matches the MSE ranking. **Holds.**

Plot: `python analysis/plot_pareto.py` → `results/processed/pareto_ppl_lut.png` (needs `results/raw/synth.csv` from PR #13).

## Observations / surprises
- The 8-bit NF4 ROM costs almost nothing: +0.7% MSE, and perplexity moves by less than 0.03 (in both directions, so that is noise).
- NF4 at g64 (4.25 b/w) still beats INT4 at g32 (4.5 b/w) on both metrics, with fewer bits.
- MXFP4 costs +4.6 perplexity over FP32, 1.8x INT4's +2.6.
- FP16 weights are indistinguishable from FP32 (26.187 both).

## Problems & fixes
- `cpu/decode/nf4.hpp` was on a different branch, so the codebook-match test was skipped in the run; checked separately: identical (PR #14).
- MXFP4 cross-check against microsoft/microxcaling: passed bit for bit, run by Trey on 2026-11-05 (`MICROXCALING_DIR` set).
- `nf4_c8` assumes the ROM stores `round(v*127)/127`. Still to confirm with David.

## Next step
Rerun both scripts after PR #17 merges (fixes the commit column). Add the NF4 and MXFP4 hardware points to the Pareto chart when those units are synthesized.
