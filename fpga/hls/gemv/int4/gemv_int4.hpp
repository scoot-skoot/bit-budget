#pragma once

#include <cstdint>
#include "fp16_type.hpp"

// Same length as the FP16 GEMV baseline (gemv/fp16): one 64-element dot product.
constexpr int GEMV_N = 64;

// INT4 packing matches fpga/hls/int4/: g=32 → two FP16 scales, 32 packed bytes.
constexpr int INT4_GROUP = 32;
constexpr int INT4_NUM_SCALES = GEMV_N / INT4_GROUP; // 2
constexpr int INT4_BYTES = GEMV_N / 2;               // 32

// Single-lane INT4→FP16 decode + FP16×FP16 MAC (float accumulator).
// End-to-end counterpart to gemv_fp16; the resource delta isolates decode cost.
void gemv_int4(
    const uint8_t weights[INT4_BYTES],
    const fp16_t scale[INT4_NUM_SCALES],
    const fp16_t x[GEMV_N],
    float& result
);
