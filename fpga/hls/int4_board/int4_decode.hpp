#pragma once
#include <cstdint>
#include "fp16_type.hpp"

// 64 weights, group size g=32 → two FP16 scales (one per group).
constexpr int INT4_N = 64;
constexpr int INT4_GROUP = 32;
constexpr int INT4_NUM_SCALES = INT4_N / INT4_GROUP; // 2
constexpr int INT4_BYTES = INT4_N / 2;               // 32 packed bytes

void int4_decode(
    const uint8_t in[INT4_BYTES],
    const fp16_t scale[INT4_NUM_SCALES],
    fp16_t out[INT4_N]
);
