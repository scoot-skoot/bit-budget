#include <cstdint>
#include <cmath>
#include <iostream>
#include <algorithm>

#include "nf4_decode.hpp"

int main()
{
    uint8_t in[NF4_BYTES] = {};
    fp16_t out[NF4_N] = {};

    const uint8_t pattern[8] = {
        0x10, 0x32, 0x54, 0x76,
        0x98, 0xBA, 0xDC, 0xFE
    };

    // Independent reference codebook.
    const float expected_values[16] = {
        -1.0000000000f,
        -0.6961928010f,
        -0.5250730515f,
        -0.3949174881f,
        -0.2844413817f,
        -0.1847734302f,
        -0.0910500363f,
         0.0000000000f,
         0.0795802996f,
         0.1609302014f,
         0.2461123019f,
         0.3379152417f,
         0.4407098293f,
         0.5626170039f,
         0.7229568362f,
         1.0000000000f
    };

    const fp16_t scale_cases[][NF4_NUM_SCALES] = {
        { static_cast<fp16_t>(0.5f),
          static_cast<fp16_t>(0.37f) },

        { static_cast<fp16_t>(0.37f),
          static_cast<fp16_t>(0.0f) },

        { static_cast<fp16_t>(0.0f),
          static_cast<fp16_t>(0.5f) },

        { static_cast<fp16_t>(1.0f),
          static_cast<fp16_t>(1.0f) }
    };

    for (int i = 0; i < NF4_BYTES; ++i)
        in[i] = pattern[i % 8];

    int failures = 0;
    float max_error = 0.0f;

    for (const auto& scales : scale_cases)
    {
        nf4_decode(in, scales, out);

        for (int i = 0; i < NF4_N; ++i)
        {
            int group = i / NF4_GROUP;

            float code = expected_values[i % 16];
            float s = static_cast<float>(scales[group]);

            // Ideal dequantization using FP32.
            float ideal = code * s;

            // Model the actual FP16 datapath.
            fp16_t rounded_code =
                static_cast<fp16_t>(code);

            fp16_t expected = static_cast<fp16_t>(
                static_cast<float>(rounded_code) * s
            );

            float got = static_cast<float>(out[i]);

            // Measure deviation from ideal FP32.
            float error = std::fabs(got - ideal);
            max_error = std::max(max_error, error);

            // Verify against expected FP16 result.
            if (got != static_cast<float>(expected))
            {
                std::cerr
                    << "Mismatch at index " << i
                    << ": expected "
                    << static_cast<float>(expected)
                    << ", got " << got << '\n';

                ++failures;
            }
        }
    }

    std::cout
        << "\nNF4 C simulation: "
        << (failures == 0 ? "PASS" : "FAIL")
        << '\n'
        << "Max error vs FP32 reference: "
        << max_error << '\n';

    return failures == 0 ? 0 : 1;
}