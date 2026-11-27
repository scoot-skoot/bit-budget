#include "nf4_decode.hpp"
#include "nf4.hpp"


/*
Decodes 32 bytes containing 64 packed NF4 weights into FP16 weights

Each nibble is an unsigned index inton the NF4 codebook.

Group Size g=32:
scale[0] applies to out[0..31].
scale[1] applies to out[32..63].
*/

void nf4_decode(
    const uint8_t in[NF4_BYTES],
    const fp16_t scale[NF4_NUM_SCALES],
    fp16_t out[NF4_N]
)
{
    #pragma HLS INTERFACE mode=s_axilite port=return
    #pragma HLS INTERFACE mode=bram port=in
    #pragma HLS INTERFACE mode=bram port=out
    #pragma HLS INTERFACE mode=bram port=scale

    decode_loop:
    for (int i{0}; i < NF4_N; ++i)
    {
        #pragma HLS PIPELINE II=1

        int byte_idx{i / 2};
        int nibble_idx{i % 2};
        int group{i / NF4_GROUP};

        out[i] = unpack_nf4<fp16_t>(
                     in[byte_idx], nibble_idx
                 ) * scale[group];
    }
}