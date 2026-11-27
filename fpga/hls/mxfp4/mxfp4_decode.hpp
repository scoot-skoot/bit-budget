#pragma once
#include <cstdint>
#include "fp16_type.hpp"

// 64 weights, Two Native MXFP4 blocks of 32 Weights.

constexpr int MXFP4_N = 64;
constexpr int MXFP4_GROUP = 32;
constexpr int MXFP4_NUM_SCALES = MXFP4_N / MXFP4_GROUP;
constexpr int MXFP4_BYTES = MXFP4_N / 2;

void mxfp4_decode(
    const uint8_t in[MXFP4_BYTES],
    const uint8_t scale[MXFP4_NUM_SCALES],
    fp16_t out[MXFP4_N]
);