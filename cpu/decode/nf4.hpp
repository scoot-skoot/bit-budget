#pragma once
#include <cstdint>

// NF4 (NormalFloat4, QLoRA): the 4-bit code is an index into a fixed 16-entry codebook,
// not a sign/exponent/mantissa encoding. Values copied from bitsandbytes 0.50.2,
// get_4bit_type("nf4") in bitsandbytes/functional.py. Index 7 is exact zero; there are
// 7 negative and 8 positive entries, so the table is not symmetric.
inline float nf4_to_float(uint8_t code)
{
    static constexpr float codebook[16] =
    {
        -1.0f,                 -0.6961928009986877f, -0.5250730514526367f, -0.39491748809814453f,
        -0.28444138169288635f, -0.18477343022823334f, -0.09105003625154495f, 0.0f,
         0.07958029955625534f,  0.16093020141124725f,  0.24611230194568634f, 0.33791524171829224f,
         0.44070982933044434f,  0.5626170039176941f,   0.7229568362236023f,  1.0f
    };

    // Only the low 4 bits select the entry
    return codebook[code & 0x0F];
}

// Same nibble order as int4.hpp: idx 0 = low nibble, idx 1 = high nibble.
// (bitsandbytes packs the high nibble first; we keep the repo's convention.)
// The weight is the codebook value times the block's absmax scale (block of 64 by default).
inline float dequant_nf4(uint8_t byte, int idx, float absmax)
{
    uint8_t nibble = (byte >> (4 * idx)) & 0x0F;
    return nf4_to_float(nibble) * absmax;
}
