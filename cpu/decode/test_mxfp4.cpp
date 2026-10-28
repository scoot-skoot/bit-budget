/*
Test that e2m1_to_float (mxfp4.hpp) works as expected
- Should take the low 4 bits and return the correct value and sign
*/


#include "mxfp4.hpp"
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>

// Unlike assert, CHECK still runs when NDEBUG is defined
static int failures = 0;

#define CHECK(cond)                                                     \
    do {                                                                \
        if (!(cond)) {                                                  \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            ++failures;                                                 \
        }                                                               \
    } while (0)

int main()
{
    // E2M1: positive values
    CHECK(e2m1_to_float(0x0) == 0.0f);
    CHECK(e2m1_to_float(0x1) == 0.5f);
    CHECK(e2m1_to_float(0x7) == 6.0f);

    // E2M1: negative values
    CHECK(e2m1_to_float(0x8) == -0.0f);
    CHECK(std::signbit(e2m1_to_float(0x8)));
    CHECK(e2m1_to_float(0x9) == -0.5f);
    CHECK(e2m1_to_float(0xF) == -6.0f);

    // Only the low 4 bits should be used
    CHECK(e2m1_to_float(0xF1) == 0.5f);
    CHECK(e2m1_to_float(0xFF) == -6.0f);

    // High and low nibble extraction
    // E8M0 = 127 corresponds to a scale of 1
    CHECK(dequant_mxfp4(0x70, 1, 127) == 6.0f);
    CHECK(dequant_mxfp4(0x07, 0, 127) == 6.0f);
    CHECK(dequant_mxfp4(0xF0, 1, 127) == -6.0f);

    // The other nibble must not affect the result
    CHECK(dequant_mxfp4(0x7F, 1, 127) == 6.0f);
    CHECK(dequant_mxfp4(0xF7, 0, 127) == 6.0f);

    // E8M0 scaling: scale = 2^(e8m0 - 127)
    CHECK(dequant_mxfp4(0x07, 0, 128) == 12.0f);
    CHECK(dequant_mxfp4(0x02, 0, 126) == 0.5f);
    CHECK(dequant_mxfp4(0x09, 0, 128) == -1.0f);

    // Exhaustive: all 16 E2M1 encodings
    constexpr float expected[16] = {
         0.0f,  0.5f,  1.0f,  1.5f,
         2.0f,  3.0f,  4.0f,  6.0f,
        -0.0f, -0.5f, -1.0f, -1.5f,
        -2.0f, -3.0f, -4.0f, -6.0f
    };

    for (int code = 0; code < 16; ++code) {
        CHECK(e2m1_to_float(static_cast<uint8_t>(code))
              == expected[code]);
    }

    // E8M0 = 255 is reserved for NaN
    CHECK(std::isnan(dequant_mxfp4(0x07, 0, 255)));

    if (failures) {
        std::printf("%d MXFP4 check(s) failed.\n", failures);
        return 1;
    }

    std::printf("All MXFP4 test cases passed.\n");
    return 0;
}
