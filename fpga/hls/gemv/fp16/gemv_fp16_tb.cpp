#include "gemv_fp16.hpp"
#include <cmath>
#include <algorithm>
#include <iostream>

int main()
{
    fp16_t weights[GEMV_N] = {};
    fp16_t x[GEMV_N] = {};

    int failures{0};
    float max_error{0.0f};

    constexpr float TOLERANCE = 1e-3f; // FP16-scale; Test 3 uses a double reference

    // Test 1: All Ones (Matrix and Vector)
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(1.0f);
        x[i] = static_cast<fp16_t>(1.0f);
    }

    float result = 0.0f;

    gemv_fp16(weights, x, result);

    {
        float error = std::fabs(result - 64.0f);
        max_error = std::max(max_error, error);
        if (error > TOLERANCE)
        {
            std::cerr << "Test 1 FAILED\n";
            ++failures;
        }
    }

    // Test 2: Mixed positive and negative values
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(
            (i % 2 == 0) ? 2.0f : -2.0f
        );

        x[i] = static_cast<fp16_t>(1.0f);
    }

    gemv_fp16(weights, x, result);

    // 32 positive and negative contributions should cancel, result = 0
    {
        float error = std::fabs(result);
        max_error = std::max(max_error, error);
        if (error > TOLERANCE)
        {
            std::cerr << "Test 2 FAILED\n";
            ++failures;
        }
    }

    // Test 3: Fractional FP16 weights
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(
            0.1f * (i % 7 + 1)
        );

        x[i] = static_cast<fp16_t>(0.25f * (i % 5 + 1));
    }

    // Independent reference in double: cast each fp16 operand to float first
    // (same as the kernel), then accumulate in double so the check is meaningful.
    double expected{0.0};

    for (int i{0}; i < GEMV_N; ++i)
    {
        expected += static_cast<double>(static_cast<float>(weights[i]))
                  * static_cast<double>(static_cast<float>(x[i]));
    }

    gemv_fp16(weights, x, result);

    float error = static_cast<float>(std::fabs(static_cast<double>(result) - expected));
    max_error = std::max(max_error, error);

    if (error > TOLERANCE)
    {
        std::cerr
            << "Test 3 FAILED: expected "
            << expected
            << ", got " << result
            << '\n';

        ++failures;
    }

    std::cout
        << "\nFP16 GEMV tests: "
        << (failures == 0 ? "PASS" : "FAIL")
        << "\nMax error: " << max_error
        << '\n';

    return failures == 0 ? 0 : 1;
}
