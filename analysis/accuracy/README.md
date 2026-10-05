# Accuracy evaluation (placeholder; partner-owned, v1 due Oct 23, v2 Oct 30)

Goal: quantize real small-LLM weights to each 4-bit format and measure how much error
each one adds. These numbers form the accuracy half of the accuracy-vs-hardware-cost chart.

| Format | Definition (what we implement) | Reference |
|---|---|---|
| INT4 (sym) | 4-bit signed ints, per-group FP16 scale, group g=32 (4.5 bits/weight) | our own (David provides) |
| NF4 | 4-bit index into the 16-value NormalFloat codebook, per-block absmax scale | QLoRA / bitsandbytes codebook |
| MXFP4 | E2M1 elements, shared E8M0 (power-of-two) scale per 32-element block (4.25 b/w) | OCP MX v1.0; microsoft/microxcaling |

Planned script: `accuracy.py`
- Models: GPT-2 small (core), TinyLlama-1.1B (v2), Qwen2.5-0.5B (stretch). Weights via Hugging Face; **never commit weights**.
- Quantization: round-to-nearest only (no GPTQ/AWQ). Configs: spec defaults + matched g=32.
- Metrics per layer x format: relative Frobenius error ||W-Ŵ||/||W||, MSE, SQNR (dB), GEMV output error ||Wx-Ŵx||/||Wx|| on real activations.
- Output: `results/raw/accuracy_<model>_<date>.csv` with columns `model,layer,format,group,rel_err,mse,sqnr_db,out_rel_err`.
- v2 also exports binary test vectors (packed weights + scales + activations + expected outputs) for the FPGA testbenches, so the hardware and the accuracy numbers come from the **same** quantizers.
- Sanity test: MXFP4 output must match microxcaling on a test block.

Activations are FP16 throughout (see `docs/decisions.md`, D-001).
