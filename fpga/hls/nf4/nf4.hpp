#pragma once
#include <cstdint>

template <typename T = float>
inline T unpack_nf4(uint8_t packed, int nibble_idx)
{
    static const T codebook[16] = {
        static_cast<T>(-1.0000000000f),
        static_cast<T>(-0.6961928010f),
        static_cast<T>(-0.5250730515f),
        static_cast<T>(-0.3949174881f),
        static_cast<T>(-0.2844413817f),
        static_cast<T>(-0.1847734302f),
        static_cast<T>(-0.0910500363f),
        static_cast<T>( 0.0000000000f),
        static_cast<T>( 0.0795802996f),
        static_cast<T>( 0.1609302014f),
        static_cast<T>( 0.2461123019f),
        static_cast<T>( 0.3379152417f),
        static_cast<T>( 0.4407098293f),
        static_cast<T>( 0.5626170039f),
        static_cast<T>( 0.7229568362f),
        static_cast<T>( 1.0000000000f)
    };

    // Extract the nibble
    uint8_t idx = (packed >> (4 * nibble_idx)) & 0x0F;

    // Retrieves decoded value from LUT
    return codebook[idx];
}