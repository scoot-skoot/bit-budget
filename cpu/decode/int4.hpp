#pragma once
#include <cstdint>

inline int8_t unpack_int4(uint8_t byte, int idx)
{
    // Get the low nibble (last 4 bits) using a mask if idx is 0
    // If idx is 1, get the high nibble
    uint8_t nibble = (byte >> (4 * idx)) & 0x0F; 

    // Use bit mask to determine if value should be negative 
    // If 3rd bit is set, we are in negative range
    if (nibble & 0x08)
        return static_cast<int8_t>(static_cast<int8_t>(nibble) - 16);

    return static_cast<int8_t>(nibble);
}

inline float dequant_int4(uint8_t byte, int idx, float scale)
{
    // Reconstructed Weight = decoded INT4 * floating-point scale
    return unpack_int4(byte, idx) * scale;
}