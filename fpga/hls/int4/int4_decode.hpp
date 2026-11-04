#pragma once
#include <cstdint>

void int4_decode(
    const uint8_t in[32],
    float scale,
    float out[64]
);


