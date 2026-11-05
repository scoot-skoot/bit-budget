#include "int4_decode.hpp"
#include "../../../cpu/decode/int4.hpp"

/*
Decodes 32 bytes containing 64 packed INT4 weights into FP16 weights.

Each byte contains two signed INT4 values.
The low nibble is decoded before the high nibble.
Group size g=32: scale[0] applies to out[0..31], scale[1] to out[32..63].
*/

void int4_decode(
    const uint8_t in[INT4_BYTES],
    const fp16_t scale[INT4_NUM_SCALES],
    fp16_t out[INT4_N]
)
{

    #pragma HLS INTERFACE mode=s_axilite port=return
    #pragma HLS INTERFACE mode=bram port=in
    #pragma HLS INTERFACE mode=bram port=out
    #pragma HLS INTERFACE mode=bram port=scale

    decode_loop:
    for (int i{0}; i < INT4_N; ++i)
    {
        #pragma HLS PIPELINE II=1

        int byte_idx{i / 2};
        int nibble_idx{i % 2};
        int group{i / INT4_GROUP}; // 0 for first 32 weights, 1 for second

        // FP16 × FP16 (D-001): cast the INT4 to fp16, then multiply by the group scale.
        out[i] = static_cast<fp16_t>(unpack_int4(in[byte_idx], nibble_idx))
               * scale[group];
    }
}
