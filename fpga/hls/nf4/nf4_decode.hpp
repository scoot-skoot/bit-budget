#pragma once
#include <cstdint>
#include "fp16_type.hpp"

// 64 weights, Group Size g = 32

constexpr int NF4_N{64};
constexpr int NF4_GROUP{32};
constexpr int NF4_NUM_SCALES = NF4_N / NF4_GROUP;
constexpr int NF4_BYTES = NF4_N / 2;

void nf4_decode(
    const uint8_t in[NF4_BYTES],
    const fp16_t scale[NF4_NUM_SCALES],
    fp16_t out[NF4_N]
);