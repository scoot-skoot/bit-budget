#include <cstdint>
#include <cstdio>
#include <cmath>
#include <iostream>
#include <algorithm>


#include "../../../cpu/decode/int4.hpp"
#include "int4_decode.hpp"


int main()
{
    uint8_t in[32] = {};
    float out[64] = {};

    float scale = 0.5f;
    
    // Representative Inputs
    in[0] = 0x70;
    in[1] = 0x8F;
    in[2] = 0xF7;

    // All 16 possible INT4 encodings
    const uint8_t pattern[8] = {
        0x10, 0x32, 0x54, 0x76,
        0x98, 0xBA, 0xDC, 0xFE
    };

    // Independetly calculated expected values
    const float expected_pattern[16] = {
        0.0f, 0.5f, 1.0f, 1.5f,
        2.0f, 2.5f, 3.0f, 3.5f,
        -4.0f, -3.5f, -3.0f, -2.5f, -2.0f, -1.5f, -1.0f, -0.5f
    };

    for (int i{0}; i < 32; ++i)
    {
        in[i] = pattern[i % 8];
    }

    // Execute the HLS kernel
    int4_decode(in, scale, out);

    int failures{0};
    float max_error{0.0f};

    for (int i{0}; i < 64; ++i)
    {
        // Expected pattern repeats everu 16 outputs
        float expected = expected_pattern[i % 16];

        float error = std::fabs(out[i] - expected);

        max_error = std::max(max_error, error);

        if (error != 0.0f)
        {
            std::cerr
                << "Mismatch at index " << i 
                << ": ex[ected " << expected <<
                ", got " << out[i]
                << '\n';

            ++failures;
        }
    }

    std::cout
        << "\nINT4 C simulaton: "
        << (failures == 0 ? "PASS" : "FAIL")
        << '\n'
        << "Max error: " << max_error
        << '\n';

    return failures == 0 ? 0 : 1;

}