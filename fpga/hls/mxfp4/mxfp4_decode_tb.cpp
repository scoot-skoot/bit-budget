#include <cstdint>
#include <cmath>
#include <iostream>
#include <random>

#include "mxfp4_decode.hpp"
#include "../../../cpu/decode/mxfp4.hpp"

int main()
{
    uint8_t in[MXFP4_BYTES] = {};
    fp16_t out[MXFP4_N] = {};
    uint8_t scales[MXFP4_NUM_SCALES] = {};

    const uint8_t pattern[8] = {
        0x10, 0x32, 0x54, 0x76,
        0x98, 0xBA, 0xDC, 0xFE
    };

    int failures = 0;
    int total_checks = 0;

    auto check_block = [&]()
    {
        mxfp4_decode(in, scales, out);

        for (int i = 0; i < MXFP4_N; ++i)
        {
            int group = i / MXFP4_GROUP;

            double reference = dequant_mxfp4(
                in[i / 2],
                i % 2,
                scales[group]
            );

            fp16_t expected =
                static_cast<fp16_t>(reference);

            float want = static_cast<float>(expected);
            float got = static_cast<float>(out[i]);

            bool match;

            if (std::isnan(want))
            {
                match = std::isnan(got);
            }
            else if (want == 0.0f && got == 0.0f)
            {
                // Check signed zero.
                match = std::signbit(want) ==
                        std::signbit(got);
            }
            else
            {
                // Includes signed infinity.
                match = got == want;
            }

            ++total_checks;

            if (!match)
            {
                ++failures;

                if (failures <= 20)
                {
                    std::cerr
                        << "Mismatch at index " << i
                        << ", scale "
                        << static_cast<int>(scales[group])
                        << ": expected " << want
                        << ", got " << got
                        << '\n';
                }
            }
        }
    };

    // Exhaustive element/scale testing.
    for (int i = 0; i < MXFP4_BYTES; ++i)
        in[i] = pattern[i % 8];

    for (int s = 0; s < 256; ++s)
    {
        scales[0] = static_cast<uint8_t>(s);
        scales[1] = static_cast<uint8_t>(255 - s);

        check_block();
    }

    // Randomized packed blocks and group scales.
    std::mt19937 rng(42);
    std::uniform_int_distribution<int> byte_dist(0, 255);

    constexpr int RANDOM_TRIALS = 1000;

    for (int trial = 0; trial < RANDOM_TRIALS; ++trial)
    {
        for (int i = 0; i < MXFP4_BYTES; ++i)
            in[i] = static_cast<uint8_t>(byte_dist(rng));

        for (int g = 0; g < MXFP4_NUM_SCALES; ++g)
            scales[g] =
                static_cast<uint8_t>(byte_dist(rng));

        check_block();
    }

    std::cout
        << "\nMXFP4 C simulation: "
        << (failures == 0 ? "PASS" : "FAIL")
        << '\n'
        << "Total checks: " << total_checks << '\n'
        << "Failures: " << failures << '\n';

    return failures == 0 ? 0 : 1;
}