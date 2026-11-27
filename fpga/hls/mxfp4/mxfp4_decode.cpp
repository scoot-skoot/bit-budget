#include "mxfp4_decode.hpp"

#ifdef __VITIS_HLS__
    #include <ap_int.h>
#else
    #include <cstring>
#endif

// Reinterpret a binary16 bit pattern as FP16.
// This is NOT a numerical integer-to-FP16 conversion.
static inline fp16_t bits_to_fp16(uint16_t bits)
{
#ifdef __VITIS_HLS__
    return rawBitsToHalf(bits);
#else
    fp16_t result;
    static_assert(sizeof(result) == sizeof(bits));
    std::memcpy(&result, &bits, sizeof(bits));
    return result;
#endif
}

// Decode an E2M1 element and apply its E8M0 scale
// directly in the FP16 representation.
static inline uint16_t decode_mxfp4_bits(
    uint8_t code,
    uint8_t scale
)
{
    // E8M0 0xFF represents NaN for the entire block.
    if (scale == 0xFF)
        return 0x7E00;

    // Move E2M1 sign bit into FP16 sign position.
    uint16_t sign = (code & 0x08) << 12;

    // Unscaled positive E2M1 values as FP16 bit patterns.
    static const uint16_t magnitude[8] = {
        0x0000, // 0.0
        0x3800, // 0.5
        0x3C00, // 1.0
        0x3E00, // 1.5
        0x4000, // 2.0
        0x4200, // 3.0
        0x4400, // 4.0
        0x4600  // 6.0
    };

    uint16_t bits = magnitude[code & 0x07];

    // Preserve positive and negative zero.
    if (bits == 0)
        return sign;

    int exponent = (bits >> 10) & 0x1F;
    uint16_t mantissa = bits & 0x03FF;

    // Apply shared E8M0 scale.
    int adjusted_exp =
        exponent + static_cast<int>(scale) - 127;

    // FP16 overflow: return signed infinity.
    if (adjusted_exp >= 31)
        return sign | 0x7C00;

    // Normal FP16 result.
    if (adjusted_exp >= 1)
    {
        return sign |
               (adjusted_exp << 10) |
               mantissa;
    }

    // FP16 subnormal or underflow.
    int shift = 1 - adjusted_exp;

    // Too small to round to a nonzero FP16 value.
    if (shift > 11)
        return sign;

    // Restore the implicit leading 1.
    uint16_t significand = 0x0400 | mantissa;

    uint16_t rounded = significand >> shift;

    // Round to nearest, ties to even.
    uint16_t remainder =
        significand & ((1u << shift) - 1u);

    uint16_t halfway = 1u << (shift - 1);

    if (remainder > halfway ||
        (remainder == halfway && (rounded & 1u)))
    {
        ++rounded;
    }

    return sign | rounded;
}

void mxfp4_decode(
    const uint8_t in[MXFP4_BYTES],
    const uint8_t scale[MXFP4_NUM_SCALES],
    fp16_t out[MXFP4_N]
)
{
    #pragma HLS INTERFACE mode=s_axilite port=return
    #pragma HLS INTERFACE mode=bram port=in
    #pragma HLS INTERFACE mode=bram port=out
    #pragma HLS INTERFACE mode=bram port=scale

    decode_loop:
    for (int i{0}; i < MXFP4_N; ++i)
    {
        #pragma HLS PIPELINE II=1

        int byte_idx{i / 2};
        int nibble_idx{i % 2};
        int group{i / MXFP4_GROUP};

        uint8_t code =
            (in[byte_idx] >> (4 * nibble_idx)) & 0x0F;

        uint16_t bits =
            decode_mxfp4_bits(code, scale[group]);

        out[i] = bits_to_fp16(bits);
    }
}