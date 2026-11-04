#pragma once

#include "fp16_type.hpp"

constexpr int GEMV_N = 64;

void gemv_fp16(
    const fp16_t weights[GEMV_N],
    const float x[GEMV_N],
    float& result
);

