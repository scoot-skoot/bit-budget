# Decision log

Each entry: date, decision, rationale, alternatives considered, consequences. Append-only; if a decision is reversed, add a new entry referencing the old one.

---

## D-001 — Activations fixed at FP16 (W4A16); only the weight path varies
**Date:** Week 1 (by 2026-10-04) · **Decided by:** David (team) · **Supersedes:** proposal v0.2 §4.2 (INT8 activations)

**Decision.** All experiments hold activations at FP16. Only the weight format (FP16 baseline → INT4 / NF4 / MXFP4) changes. The baseline is FP16 weights × FP16 activations.

**Rationale.**
- It is the real deployment setting: weight-only 4-bit quantization with FP16 activations (W4A16) is what llama.cpp, AWQ and GPTQ run, so results transfer to real systems.
- Clean experiment: changing activation precision too would vary two things at once.
- It makes the "quantization tax" concrete: every format must decode its 4-bit weights to FP16 before the multiply.
- Stated in the Week-1 research plan for the advisor (Dr. Ryou).

**Known consequence / mitigation.** On an FPGA the FP16 MAC is large relative to the decode logic, so total-unit area can hide format differences. Mitigation: report **decode-stage cost separately** from total unit cost (both numbers in every table).

**Stretch.** Swap in an INT8-activation MAC (decode units unchanged) and rerun synthesis, to show *when* the format's cost matters ("format cost depends on what it is paired with").

**Note.** The Week-2 CPU baseline (`cpu/src/gemv_naive.cpp`) still uses FP32 activations for the first FP32/FP16-weight runs; moving activations to FP16 storage is a TODO in `gemv_fp16.hpp`.

---

## D-002 — Benchmark shapes from GPT-2 small linear layers
**Date:** 2026-10-04

**Decision.** The CPU GEMV baseline uses GPT-2 small (d_model = 768) shapes, with y = W·x, W of size M×N (M = outputs, N = inputs):
- **768 × 768** — attention output projection (`c_proj` of attention; the fused QKV `c_attn` is 768→2304)
- **768 × 3072** — MLP down-projection (`mlp.c_proj`, 3072 → 768)
- **3072 × 768** — MLP up-projection (`mlp.c_fc`, 768 → 3072), added so both MLP orientations are covered

TinyLlama-1.1B shapes (2048×2048, 256×2048, 5632×2048) are added in Week 3 per the proposal.

**Rationale.** Real LLM shapes rather than arbitrary square sizes; small enough to iterate quickly. Caveat: GPT-2 weights (fp32 ≈ 2.4–9.4 MB per layer) may partly fit in a large L3, so these shapes are not guaranteed DRAM-bound — that is something to *measure*, and the TinyLlama shapes plus a size sweep cover the DRAM-bound regime.

---

## D-003 — Single microbenchmark: GEMV (batch-1 decode)
**Date:** Week 1 (by 2026-10-04)

**Decision.** Scope is a single matrix-multiply microbenchmark, run as GEMV (matrix × vector), because batch-1 token generation is GEMV and that is the memory-bound case the quantization tax is about. GEMM (batch > 1) is out of scope unless needed as a contrast point.

---

## D-004 — Nanofab: not used
**Date:** Week 1 · Stated in the Week-1 research plan for Dr. Ryou (Jae).
**Rationale.** Not on the critical path and doesn't strengthen the research question; the semiconductor angle is datapath area/timing on FPGA resources.
