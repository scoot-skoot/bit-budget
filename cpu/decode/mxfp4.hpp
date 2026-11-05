#pragma once

#include <cstdint>
#include <cmath>


// Takes the low 4 bits.
// The magnitude of the code is code &0x7
// Indexes {0, 0.5, 1, 1.5, 2, 3, 4, 6}
// If code & 0x8 is set, negate it
inline float e2m1_to_float(uint8_t code)
{
    // Only 8 possible nonnegative values, so having a lookup table makes sense vs computing every time
    static constexpr float values[8] = 
    {
        0.0f, 0.5f, 1.0f, 1.5f,
        2.0f, 3.0f, 4.0f, 6.0f
    };

    code &= 0x0F;
    float magnitude = values[code & 0x07]; // 0, 1, 2 bits

    // Check sign bit
    if (code & 0x08)
        magnitude = -magnitude;

    return magnitude;
}



/*
- Gets the nibble in same fashion as seen in int4.hpp
- Returns the scaled dequantized value
*/
inline float dequant_mxfp4(uint8_t byte, int idx, uint8_t e8m0)
{
        // E8M0 code 255 reserved for NaN
        if (e8m0 == 255)
            return std::nanf("");

    // Extract nibble (1 - high, 0 - low)
    uint8_t nibble = (byte >> (4 *idx)) & 0x0F;
    
    float value = e2m1_to_float(nibble);
    
    // e8m0 == 0 gives us 2 ^ -127 (Decodes normally)
    float scale = std::ldexp(1.0f, static_cast<int>(e8m0) - 127);

    return value * scale;
}


