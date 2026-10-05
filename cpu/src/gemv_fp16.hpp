// gemv_fp16.hpp - FP16-weight GEMV variant (STUB, Week 2 Thu task).
#pragma once
#include <cstdint>
#include <vector>

namespace bb {

// Storage type for FP16 weights. GCC/Clang on x86-64 support _Float16 natively
// (with -march=native using F16C/AVX512-FP16 when available). Fallback: raw
// uint16 bits + software conversion (slow - only for portability).
#if defined(__FLT16_MANT_DIG__)
using half_t = _Float16;
#define BB_NATIVE_FP16 1
inline half_t float_to_half(float f) { return static_cast<_Float16>(f); }
inline float half_to_float(half_t h) { return static_cast<float>(h); }
#else
using half_t = uint16_t;
#define BB_NATIVE_FP16 0
half_t float_to_half(float f);   // TODO: round-to-nearest-even software path
float half_to_float(half_t h);
#endif

// y[M] = W[M x N] (FP16, row-major) * x[N] (FP32), accumulate in FP32.
// TODO(week2): activations should become FP16 storage too (W16A16 baseline per
//              docs/decisions.md D-001); currently x is FP32 to match gemv_naive.
// TODO(week2): verify the compiler hoists the conversion (check `perf annotate`)
//              and decide whether conversion cost belongs in the "decode tax".
void gemv_fp16_weights(const half_t* W, const float* x, float* y, int64_t M, int64_t N);

}  // namespace bb
