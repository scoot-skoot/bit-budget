#include "gemv_int4.hpp"
#include "../../../../cpu/decode/int4.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>

// Build a double-precision reference that follows the *kernel* math:
//   1) unpack INT4 → int
//   2) cast to fp16, multiply by fp16 scale  (same as int4_decode / D-001)
//   3) cast weight and x to float, multiply
//   4) accumulate in double (wider than the float MAC, so the check is meaningful)
static double reference_dot(
    const uint8_t weights[INT4_BYTES],
    const fp16_t scale[INT4_NUM_SCALES],
    const fp16_t x[GEMV_N]
)
{
    double expected{0.0};
    for (int j{0}; j < GEMV_N; ++j)
    {
        const int byte_idx{j / 2};
        const int nibble_idx{j % 2};
        const int group{j / INT4_GROUP};

        const fp16_t w =
            static_cast<fp16_t>(unpack_int4(weights[byte_idx], nibble_idx))
            * scale[group];

        expected += static_cast<double>(static_cast<float>(w))
                  * static_cast<double>(static_cast<float>(x[j]));
    }
    return expected;
}

int main()
{
    uint8_t weights[INT4_BYTES] = {};
    fp16_t scale[INT4_NUM_SCALES] = {};
    fp16_t x[GEMV_N] = {};

    int failures{0};
    float max_error{0.0f};

    // Same absolute floor as the FP16 GEMV baseline TB (PR #9).
    // Extra FP16 scale mul can add ~1 ulp per product; 1e-3 still covers N=64
    // for the modest magnitudes used below (matches int4_decode_tb REL/ABS ~1e-3).
    constexpr float TOLERANCE = 1e-3f;

    // ---- Test 1: all INT4 = 1, scale = 1, x = 1 → sum = 64 ----
    // Pack two signed +1 nibbles per byte: low=1, high=1 → 0x11.
    for (int i{0}; i < INT4_BYTES; ++i)
        weights[i] = 0x11;
    scale[0] = static_cast<fp16_t>(1.0f);
    scale[1] = static_cast<fp16_t>(1.0f);
    for (int j{0}; j < GEMV_N; ++j)
        x[j] = static_cast<fp16_t>(1.0f);

    float result{0.0f};
    gemv_int4(weights, scale, x, result);
    {
        const float error = std::fabs(result - 64.0f);
        max_error = std::max(max_error, error);
        if (error > TOLERANCE)
        {
            std::cerr << "Test 1 FAILED: expected 64, got " << result << '\n';
            ++failures;
        }
    }

    // ---- Test 2: +2 / -2 alternating INT4, scale=1, x=1 → cancel to 0 ----
    // Even j: +2 (nibble 0x2), odd j: -2 (nibble 0xE). Byte = high<<4 | low.
    for (int i{0}; i < INT4_BYTES; ++i)
        weights[i] = 0xE2; // low=+2, high=-2
    scale[0] = static_cast<fp16_t>(1.0f);
    scale[1] = static_cast<fp16_t>(1.0f);
    for (int j{0}; j < GEMV_N; ++j)
        x[j] = static_cast<fp16_t>(1.0f);

    gemv_int4(weights, scale, x, result);
    {
        const float error = std::fabs(result);
        max_error = std::max(max_error, error);
        if (error > TOLERANCE)
        {
            std::cerr << "Test 2 FAILED: expected 0, got " << result << '\n';
            ++failures;
        }
    }

    // ---- Test 3: mixed nibbles, different scales per group, fractional x ----
    // Cycle through all 16 INT4 codes (same pattern as int4_decode_tb).
    const uint8_t pattern[8] = {
        0x10, 0x32, 0x54, 0x76,
        0x98, 0xBA, 0xDC, 0xFE
    };
    for (int i{0}; i < INT4_BYTES; ++i)
        weights[i] = pattern[i % 8];

    scale[0] = static_cast<fp16_t>(0.5f);
    scale[1] = static_cast<fp16_t>(0.25f);

    for (int j{0}; j < GEMV_N; ++j)
        x[j] = static_cast<fp16_t>(0.25f * (j % 5 + 1));

    const double expected = reference_dot(weights, scale, x);
    gemv_int4(weights, scale, x, result);

    {
        const float error =
            static_cast<float>(std::fabs(static_cast<double>(result) - expected));
        max_error = std::max(max_error, error);
        if (error > TOLERANCE)
        {
            std::cerr
                << "Test 3 FAILED: expected " << expected
                << ", got " << result << '\n';
            ++failures;
        }
    }

    std::cout
        << "\nINT4 GEMV tests: "
        << (failures == 0 ? "PASS" : "FAIL")
        << "\nMax error: " << max_error
        << '\n';

    return failures == 0 ? 0 : 1;
}
