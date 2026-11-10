#include "gemv_int4.hpp"
#include "../../../../cpu/decode/int4.hpp" // unpack_int4 (same CPU golden as int4_decode)

// End-to-end INT4 GEMV: unpack + scale to FP16, then FP16×FP16 MAC into float.
// Mirrors gemv_fp16 (PR #9): N=64, fp16_t x, float accumulator, same interface style.
void gemv_int4(
    const uint8_t weights[INT4_BYTES],
    const fp16_t scale[INT4_NUM_SCALES],
    const fp16_t x[GEMV_N],
    float& result
)
{
#pragma HLS INTERFACE s_axilite port=return
#pragma HLS INTERFACE bram port=weights
#pragma HLS INTERFACE bram port=scale
#pragma HLS INTERFACE bram port=x
#pragma HLS INTERFACE s_axilite port=result

    float acc{0.0f};

    gemv_loop:
    for (int j{0}; j < GEMV_N; ++j)
    {
#pragma HLS PIPELINE II=1
        // Low nibble first (idx 0), then high — same packing as int4_decode / cpu/decode.
        const int byte_idx{j / 2};
        const int nibble_idx{j % 2};
        const int group{j / INT4_GROUP}; // 0 for j in [0,31], 1 for [32,63]

        // FP16 × FP16 decode (D-001): INT4 → fp16, then × group scale (also fp16).
        const fp16_t w =
            static_cast<fp16_t>(unpack_int4(weights[byte_idx], nibble_idx))
            * scale[group];

        // Cast both FP16 operands to float before multiply (same as gemv_fp16).
        acc += static_cast<float>(w) * static_cast<float>(x[j]);
    }

    result = acc;
}
