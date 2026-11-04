#include "nf4.hpp"
#include <cmath>
#include <cstdio>

// Unlike assert, CHECK still runs when NDEBUG is defined
static int failures = 0;
#define CHECK(cond)                                                    \
    do {                                                               \
        if (!(cond)) {                                                 \
            std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            ++failures;                                                \
        }                                                              \
    } while (0)

int main()
{
    // Endpoints and the exact zero
    CHECK(nf4_to_float(0x0) == -1.0f);
    CHECK(nf4_to_float(0x7) == 0.0f);
    CHECK(nf4_to_float(0xF) == 1.0f);

    // Spot checks against the QLoRA / bitsandbytes table
    CHECK(std::fabs(nf4_to_float(0x1) - -0.6961928f) < 1e-6f);
    CHECK(std::fabs(nf4_to_float(0x8) - 0.0795803f) < 1e-6f);
    CHECK(std::fabs(nf4_to_float(0xE) - 0.7229568f) < 1e-6f);

    // Only the low 4 bits should be used
    CHECK(nf4_to_float(0xF0) == -1.0f);
    CHECK(nf4_to_float(0x3F) == 1.0f);

    // Exhaustive: strictly increasing, 7 negative and 8 positive entries, all within [-1, 1]
    int negatives = 0, positives = 0;
    for (int code = 0; code < 16; ++code) {
        float v = nf4_to_float(static_cast<uint8_t>(code));
        CHECK(v >= -1.0f && v <= 1.0f);
        if (code > 0)
            CHECK(v > nf4_to_float(static_cast<uint8_t>(code - 1)));
        negatives += v < 0.0f;
        positives += v > 0.0f;
    }
    CHECK(negatives == 7);
    CHECK(positives == 8);

    // High and low nibble extraction
    CHECK(dequant_nf4(0xF0, 1, 1.0f) == 1.0f);
    CHECK(dequant_nf4(0x0F, 0, 1.0f) == 1.0f);
    CHECK(dequant_nf4(0x07, 0, 1.0f) == 0.0f);

    // The other nibble must not leak into the result
    CHECK(dequant_nf4(0xF0, 0, 1.0f) == -1.0f);
    CHECK(dequant_nf4(0x0F, 1, 1.0f) == -1.0f);

    // Absmax scaling
    CHECK(dequant_nf4(0x0F, 0, 0.25f) == 0.25f);
    CHECK(dequant_nf4(0x00, 0, 0.25f) == -0.25f);
    CHECK(std::fabs(dequant_nf4(0x01, 0, 2.0f) - -1.3923856f) < 1e-6f);
    CHECK(dequant_nf4(0x0F, 0, 0.0f) == 0.0f);

    if (failures) {
        std::printf("%d NF4 check(s) failed.\n", failures);
        return 1;
    }
    std::printf("All NF4 test cases passed.\n");
    return 0;
}
