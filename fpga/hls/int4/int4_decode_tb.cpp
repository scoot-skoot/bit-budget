#include <cstdint>
#include <cmath>
#include <iostream>
#include <algorithm>

#include "int4_decode.hpp"

int main()
{
    uint8_t in[32] = {};
    float out[64] = {};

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

    const float scales[] = {
        0.5f,
        0.37f,
        0.0f
    };

    // Initialize packed input bytes
    for (int i = 0; i < 32; ++i)
    {
        in[i] = pattern[i % 8];
    }

    int failures = 0;
    float max_error = 0.0f;

    // Test every scale
    for (float scale : scales)
    {
        // Execute HLS kernel
        int4_decode(in, scale, out);

        // Verify all outputs
        for (int i = 0; i < 64; ++i)
        {
            float expected =
                expected_values[i % 16] * scale;

            float error =
                std::fabs(out[i] - expected);

            max_error = std::max(max_error, error);

            if (error > 1e-6f)
            {
                std::cerr
                    << "Mismatch at scale " << scale
                    << ", index " << i
                    << ": expected " << expected
                    << ", got " << out[i]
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