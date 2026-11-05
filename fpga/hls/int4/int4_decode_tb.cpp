#include <cstdint>
#include <cmath>
#include <iostream>
#include <algorithm>

#include "int4_decode.hpp"

int main()
{
    uint8_t in[INT4_BYTES] = {};
    fp16_t out[INT4_N] = {};

    // All 16 possible INT4 encodings
    const uint8_t pattern[8] = {
        0x10, 0x32, 0x54, 0x76,
        0x98, 0xBA, 0xDC, 0xFE
    };

    // Independent reference values (before scaling)
    const int expected_values[16] = {
         0,  1,  2,  3,
         4,  5,  6,  7,
        -8, -7, -6, -5,
        -4, -3, -2, -1
    };

    // Cover 0.5, 0.37, and 0 across both groups (different scale per group).
    const fp16_t scale_cases[][INT4_NUM_SCALES] = {
        { static_cast<fp16_t>(0.5f),  static_cast<fp16_t>(0.37f) },
        { static_cast<fp16_t>(0.37f), static_cast<fp16_t>(0.0f)  },
        { static_cast<fp16_t>(0.0f),  static_cast<fp16_t>(0.5f)  },
    };

    // Initialize packed input bytes
    for (int i = 0; i < INT4_BYTES; ++i)
    {
        in[i] = pattern[i % 8];
    }

    int failures = 0;
    float max_error = 0.0f;

    // FP16 relative tolerance (~1e-3); also allow a small absolute floor for zeros.
    constexpr float REL_TOL = 1e-3f;
    constexpr float ABS_TOL = 1e-3f;

    for (const auto& scales : scale_cases)
    {
        int4_decode(in, scales, out);

        for (int i = 0; i < INT4_N; ++i)
        {
            int group = i / INT4_GROUP;
            float expected =
                expected_values[i % 16] * static_cast<float>(scales[group]);
            float got = static_cast<float>(out[i]);
            float error = std::fabs(got - expected);

            max_error = std::max(max_error, error);

            float denom = std::max(std::fabs(expected), ABS_TOL);
            float rel = error / denom;

            if (rel > REL_TOL)
            {
                std::cerr
                    << "Mismatch at scales ["
                    << static_cast<float>(scales[0]) << ", "
                    << static_cast<float>(scales[1]) << "]"
                    << ", index " << i
                    << ": expected " << expected
                    << ", got " << got
                    << '\n';

                ++failures;
            }
        }
    }

    std::cout
        << "\nINT4 C simulation: "
        << (failures == 0 ? "PASS" : "FAIL")
        << '\n'
        << "Max error: " << max_error
        << '\n';

    return failures == 0 ? 0 : 1;
}
