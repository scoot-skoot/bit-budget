#include "gemv_fp16.hpp"
#include <cmath>
#include <algorithm>
#include <iostream>

int main()
{
    fp16_t weights[GEMV_N] = {};
    float x[GEMV_N] = {};

    int failures{0};
    float max_error{0.0f};

    constexpr float TOLERANCE = 1e-4f;

    // Test 1: All Ones (Matrix and Vector)
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(1.0f);
        x[i] = 1.0f;
    }

    float result = 0.0f;

    gemv_fp16(weights, x, result);

    if (std::fabs(result - 64.0f) > TOLERANCE)
    {
        std::cerr << "Test 1 FAILED\n";
        ++failures;
    }
    
    // Test 2: Mixed positive and negative values
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(
            (i % 2 == 0) ? 2.0f : -2.0f
        );
        
        x[i] = 1.0f;
    }

    gemv_fp16(weights, x, result);

    // 32 positive and negative contributions shold cancel, result = 0
    if (std::fabs(result) > TOLERANCE)
    {
        std::cerr << "Test 2 FAILED\n";
        ++failures;
    }

    

    // Test 3: Fractional FP16 weights
    for (int i{0}; i < GEMV_N; ++i)
    {
        weights[i] = static_cast<fp16_t>(
            0.1f * (i % 7 + 1)
        );

        x[i] = 0.25f * (i % 5 + 1);
    }

    // Independence calculation as reference
    float expected{0.0f};

    for (int i{0}; i < GEMV_N; ++i)
    {
        expected += static_cast<float>(weights[i] * x[i]);
    }

    gemv_fp16(weights, x, result);

    float error = std::fabs(result - expected);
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
