#include "fp16_type.hpp"
#include "gemv_fp16.hpp"


void gemv_fp16(
    const fp16_t weights[GEMV_N],
    const float x[GEMV_N],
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
        acc += static_cast<float>(weights[j]) * x[j];
    }

    result = acc;
}