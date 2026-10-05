// gemv_naive.cpp - Week 2 baseline: y = W * x, the core op of batch-1 LLM decode.
//
//   W : M x N, row-major (M = output features, N = input features)
//   x : N      y : M
//
// Precisions (weights; activations are FP32 in the Week-2 baseline):
//   fp32 : W stored FP32                      -> 4 B/weight
//   fp16 : W stored FP16, converted on load   -> 2 B/weight   (stub, see gemv_fp16.*)
//
// Every run is checked against a double-precision reference before timing.
//
// Usage:
//   gemv_bench [--precision fp32|fp16] [--M 768] [--N 768] [--warmup 5] [--reps 30]
//              [--threads 1] [--csv results/raw/gemv.csv] [--seed 42]
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>

#include "gemv_fp16.hpp"
#include "harness.hpp"

#if defined(BB_HAVE_OPENMP)
#include <omp.h>
#endif

#ifndef BB_BUILD_FLAGS
#define BB_BUILD_FLAGS "unknown"
#endif

namespace {

// The baseline kernel. Deliberately simple: no tiling, no explicit SIMD.
void gemv_fp32(const float* W, const float* x, float* y, int64_t M, int64_t N) {
#if defined(BB_HAVE_OPENMP)
#pragma omp parallel for schedule(static)
#endif
    for (int64_t i = 0; i < M; ++i) {
        const float* row = W + i * N;
        float acc = 0.0f;
        for (int64_t j = 0; j < N; ++j) acc += row[j] * x[j];
        y[i] = acc;
    }
}

// Double-precision reference on the *same* (possibly rounded) weights.
void gemv_ref(const std::vector<double>& W, const std::vector<double>& x, std::vector<double>& y,
              int64_t M, int64_t N, std::vector<double>& absdot) {
    for (int64_t i = 0; i < M; ++i) {
        double acc = 0.0, a = 0.0;
        for (int64_t j = 0; j < N; ++j) {
            acc += W[i * N + j] * x[j];
            a += std::fabs(W[i * N + j] * x[j]);
        }
        y[i] = acc;
        absdot[i] = a;
    }
}

// Error normalised by sum|w*x| per row: robust when y_i is near zero.
// FP32 accumulation over N terms should stay well below ~N * 2^-24.
bool check(const std::vector<float>& y, const std::vector<double>& ref,
           const std::vector<double>& absdot, int64_t N, double* max_err_out) {
    double max_err = 0.0;
    for (size_t i = 0; i < y.size(); ++i) {
        double denom = absdot[i] > 0 ? absdot[i] : 1.0;
        max_err = std::max(max_err, std::fabs(y[i] - ref[i]) / denom);
    }
    *max_err_out = max_err;
    double tol = 4.0 * static_cast<double>(N) * std::ldexp(1.0, -24);
    return max_err <= tol;
}

struct Args {
    std::string precision = "fp32";
    int64_t M = 768, N = 768;
    int warmup = 5, reps = 30, threads = 1;
    std::string csv;
    unsigned seed = 42;
};

void usage() {
    std::puts("gemv_bench [--precision fp32|fp16] [--M n] [--N n] [--warmup n] [--reps n]\n"
              "           [--threads n] [--csv path] [--seed n]");
}

Args parse(int argc, char** argv) {
    Args a;
    for (int i = 1; i < argc; ++i) {
        std::string k = argv[i];
        auto next = [&]() -> const char* {
            if (i + 1 >= argc) { usage(); std::exit(2); }
            return argv[++i];
        };
        if (k == "--precision") a.precision = next();
        else if (k == "--M") a.M = std::atoll(next());
        else if (k == "--N") a.N = std::atoll(next());
        else if (k == "--warmup") a.warmup = std::atoi(next());
        else if (k == "--reps") a.reps = std::atoi(next());
        else if (k == "--threads") a.threads = std::atoi(next());
        else if (k == "--csv") a.csv = next();
        else if (k == "--seed") a.seed = static_cast<unsigned>(std::atoi(next()));
        else if (k == "-h" || k == "--help") { usage(); std::exit(0); }
        else { std::fprintf(stderr, "unknown arg: %s\n", k.c_str()); usage(); std::exit(2); }
    }
    if (a.M <= 0 || a.N <= 0 || a.reps <= 0 || a.threads <= 0) { usage(); std::exit(2); }
    return a;
}

}  // namespace

int main(int argc, char** argv) {
    Args a = parse(argc, argv);
#if defined(BB_HAVE_OPENMP)
    omp_set_num_threads(a.threads);
#else
    if (a.threads != 1) {
        std::fprintf(stderr, "built without OpenMP; forcing --threads 1\n");
        a.threads = 1;
    }
#endif
    const int64_t M = a.M, N = a.N;

    // Weights ~ N(0, 0.02) like GPT-2 init; activations ~ N(0, 1).
    std::mt19937 rng(a.seed);
    std::normal_distribution<float> wdist(0.0f, 0.02f), xdist(0.0f, 1.0f);
    std::vector<float> Wf(static_cast<size_t>(M * N)), x(static_cast<size_t>(N)),
        y(static_cast<size_t>(M), 0.0f);
    for (auto& w : Wf) w = wdist(rng);
    for (auto& v : x) v = xdist(rng);

    std::vector<bb::half_t> Wh;
    std::vector<double> Wd(Wf.size()), xd(x.begin(), x.end()), ref(static_cast<size_t>(M)),
        absdot(static_cast<size_t>(M));
    double bytes_per_weight = 0;

    if (a.precision == "fp32") {
        for (size_t i = 0; i < Wf.size(); ++i) Wd[i] = Wf[i];
        bytes_per_weight = 4;
    } else if (a.precision == "fp16") {
        Wh.resize(Wf.size());
        for (size_t i = 0; i < Wf.size(); ++i) {
            Wh[i] = bb::float_to_half(Wf[i]);
            Wd[i] = bb::half_to_float(Wh[i]);   // reference uses the rounded weights
        }
        bytes_per_weight = 2;
        std::vector<float>().swap(Wf);          // free FP32 copy
    } else {
        std::fprintf(stderr, "unsupported precision '%s' (fp32|fp16; int4/nf4/mxfp4 TODO)\n",
                     a.precision.c_str());
        return 2;
    }

    auto run = [&]() {
        if (a.precision == "fp32") gemv_fp32(Wf.data(), x.data(), y.data(), M, N);
        else bb::gemv_fp16_weights(Wh.data(), x.data(), y.data(), M, N);
    };

    // 1) correctness
    run();
    gemv_ref(Wd, xd, ref, M, N, absdot);
    double err = 0;
    bool ok = check(y, ref, absdot, N, &err);
    std::printf("[check] precision=%s M=%lld N=%lld max_norm_err=%.3e -> %s\n",
                a.precision.c_str(), static_cast<long long>(M), static_cast<long long>(N), err,
                ok ? "PASS" : "FAIL");
    if (!ok) return 1;

    // 2) timing
    bb::ResultRow r;
    r.kernel = "gemv_naive";
    r.precision = a.precision;
    r.M = M; r.N = N; r.threads = a.threads;
    r.t = bb::time_kernel(run, a.warmup, a.reps);
    r.flops = 2.0 * static_cast<double>(M) * static_cast<double>(N);
    // Compulsory traffic model: every weight once + x once + y once (FP32 x/y).
    r.bytes = bytes_per_weight * M * N + 4.0 * N + 4.0 * M;

    // Keep the optimiser honest: consume y.
    volatile float sink = 0; for (float v : y) sink = sink + v; (void)sink;

    std::printf("[build] %s | warmup=%d reps=%d\n", BB_BUILD_FLAGS, a.warmup, a.reps);
    bb::print_row(r);
    if (!a.csv.empty()) {
        bb::append_csv(a.csv, r);
        std::printf("[csv] appended -> %s\n", a.csv.c_str());
    }
    return 0;
}
