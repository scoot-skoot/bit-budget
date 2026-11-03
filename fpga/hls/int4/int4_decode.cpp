#include "int4_decode.hpp"
#include "../../../cpu/decode/int4.hpp"

/*
Decodes 32 bytes containing 64 packed INT4 weights into decoded weights 

Each  byte contains two signed INT4 values.
The low nibble is coded before the high nibble.
*/

void int4_decode(const uint8_t in[32], float scale, float out[64])
{

    #pragma HLS INTERFACE mode=s_axilite port=return
    #pragma HLS INTERFACE mode=bram port=in
    #pragma HLS INTERFACE mode=bram port=out
    #pragma HLS ARRAY_PARTITION variable=in type=cyclic factor=2
    #pragma HLS INTERFACE mode=s_axilite port=scale

    decode_loop:
    for (int i{0}; i < 64; ++i)
    {
        #pragma HLS PIPELINE II=1

        int byte_idx{i/2};
        int nibble_idx{i%2};
        
        out[i] = dequant_int4(in[byte_idx], nibble_idx, scale);
    }
}