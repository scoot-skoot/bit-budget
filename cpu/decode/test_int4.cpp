#include "int4.hpp"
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
    // Low nibble
    CHECK(unpack_int4(0x00, 0) == 0);
    CHECK(unpack_int4(0x07, 0) == 7);
    CHECK(unpack_int4(0x08, 0) == -8);
    CHECK(unpack_int4(0x0F, 0) == -1);

    // High nibble, including negative values
    CHECK(unpack_int4(0x70, 1) == 7);
    CHECK(unpack_int4(0x80, 1) == -8);
    CHECK(unpack_int4(0xF0, 1) == -1);

    // The other nibble must not leak into the result
    CHECK(unpack_int4(0xF7, 0) == 7);
    CHECK(unpack_int4(0x7F, 1) == 7);

    // Exhaustive: every byte, both nibbles
    for (int b = 0; b < 256; ++b) {
        for (int idx = 0; idx < 2; ++idx) {
            int n = (b >> (4 * idx)) & 0x0F;
            int expected = (n >= 8) ? n - 16 : n;
            CHECK(unpack_int4(static_cast<uint8_t>(b), idx) == expected);
        }
    }

    // Scaling
    CHECK(std::fabs(dequant_int4(0x70, 1, 0.5f) - 3.5f) < 1e-6f);
    CHECK(std::fabs(dequant_int4(0x80, 1, 0.25f) - -2.0f) < 1e-6f);

    if (failures) {
        std::printf("%d INT4 check(s) failed.\n", failures);
        return 1;
    }
    std::printf("All INT4 test cases passed.\n");
    return 0;
}
