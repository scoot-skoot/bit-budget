#include <cstdint>
#include "../../../cpu/decode/int4.hpp"

/*
Decodes 32 bytes containing 64 packed INT4 weights into decoded weights 

Each  byte contains two signed INT4 values.
The low nibble is coded before the high nibble.
*/

void int4_decode(const uint8_t in[32], float scale, float out[64])
{


    for (int i{0}; i < 64; ++i)
    {
        int byte_idx{i/2};
        int nibble_idx{i%2};
        
        out[i] = dequant_int4(in[byte_idx], nibble_idx, scale);
    }
}