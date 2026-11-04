#include "fp16_type.hpp"
#include "gemv_fp16.hpp"


void gemv_fp16(
    const fp16_t weights[GEMV_N],
    const float x[GEMV_N],
    float& result
)
{
    float acc{0.0f};

    for (int j{0}; j < GEMV_N; ++j)
    {
        acc += static_cast<float>(weights[j]) * x[j];
    }

    result = acc;
}