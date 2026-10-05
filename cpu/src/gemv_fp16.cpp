#include "gemv_fp16.hpp"

#include <cstring>

namespace bb {

#if !BB_NATIVE_FP16
// Portable fallback (no NaN/denormal care) - TODO: replace or test properly.
half_t float_to_half(float f) {
    uint32_t b; std::memcpy(&b, &f, 4);
    uint32_t sign = (b >> 16) & 0x8000u;
    int32_t exp = static_cast<int32_t>((b >> 23) & 0xFF) - 127 + 15;
    uint32_t mant = b & 0x7FFFFFu;
    if (exp <= 0) return static_cast<half_t>(sign);          // flush to zero (TODO)
    if (exp >= 31) return static_cast<half_t>(sign | 0x7C00u); // inf (TODO)
    uint32_t h = sign | (static_cast<uint32_t>(exp) << 10) | (mant >> 13);
    if (mant & 0x1000u) h += 1;                                // round (not RNE: TODO)
    return static_cast<half_t>(h);
}
float half_to_float(half_t h) {
    uint32_t sign = (h & 0x8000u) << 16, exp = (h >> 10) & 0x1F, mant = h & 0x3FFu;
    uint32_t b = exp == 0 ? sign : (sign | ((exp - 15 + 127) << 23) | (mant << 13));
    float f; std::memcpy(&f, &b, 4); return f;
}
#endif

void gemv_fp16_weights(const half_t* W, const float* x, float* y, int64_t M, int64_t N) {
    // Naive: one row at a time, convert each weight to FP32, FMA into FP32 accumulator.
    // KNOWN ISSUE (smoke test, Oct 4): on the dev box this is ~7x slower than fp32.
    //   GCC emits scalar `vcvtsh2ss mem,%xmm0,%xmm0`, which merges into xmm0 and
    //   likely creates a false loop-carried dependency. Investigate in Week 2 with
    //   `perf annotate`; fix candidates: convert 8/16 at a time with _mm256_cvtph_ps (F16C).
    //   Until fixed, fp16 numbers measure the conversion, NOT memory traffic.
    // TODO(week3): this is where the "decode" step lives for FP16; INT4/NF4/MXFP4
    //              variants will replace half_to_float with their own decode.
#if defined(BB_HAVE_OPENMP)
#pragma omp parallel for schedule(static)
#endif
    for (int64_t i = 0; i < M; ++i) {
        const half_t* row = W + i * N;
        float acc = 0.0f;
        for (int64_t j = 0; j < N; ++j) acc += half_to_float(row[j]) * x[j];
        y[i] = acc;
    }
}

}  // namespace bb
