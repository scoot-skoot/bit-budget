#pragma once

#include "fp16_type.hpp"

constexpr int GEMV_N = 64;

// Single-lane FP16×FP16 dot-product baseline (one 64-element output),
// not a full multi-row GEMV. Used for end-to-end comparison vs quantized paths.
void gemv_fp16(
    const fp16_t weights[GEMV_N],
    const fp16_t x[GEMV_N],
    float& result
);
