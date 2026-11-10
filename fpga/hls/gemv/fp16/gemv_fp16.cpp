#include "fp16_type.hpp"
#include "gemv_fp16.hpp"

// Single-lane baseline: one 64-element FP16×FP16 dot product → float accumulator.
void gemv_fp16(
    const fp16_t weights[GEMV_N],
    const fp16_t x[GEMV_N],
    float& result
)
{
#pragma HLS INTERFACE s_axilite port=return
#pragma HLS INTERFACE bram port=weights
#pragma HLS INTERFACE bram port=x
#pragma HLS INTERFACE s_axilite port=result

    float acc{0.0f};

    gemv_loop:
    for (int j{0}; j < GEMV_N; ++j)
    {
#pragma HLS PIPELINE II=1
        // Cast both FP16 operands to float before multiply (float accumulator).
        acc += static_cast<float>(weights[j]) * static_cast<float>(x[j]);
    }

    result = acc;
}
