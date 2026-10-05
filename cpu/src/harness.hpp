// harness.hpp - timing + CSV output shared by every CPU kernel.
//
// Measurement rules (see docs/measurement_protocol.md):
//   * `warmup` untimed runs first (caches, page faults, frequency ramp)
//   * `reps` timed runs, each timed individually with steady_clock
//   * report median (primary), min, max in nanoseconds
#pragma once
#include <cstdint>
#include <functional>
#include <string>
#include <vector>

namespace bb {

struct TimingStats {
    double median_ns = 0, min_ns = 0, max_ns = 0;
    int reps = 0;
};

// Runs fn() `warmup` times untimed, then `reps` timed runs.
TimingStats time_kernel(const std::function<void()>& fn, int warmup, int reps);

struct ResultRow {
    std::string kernel;     // e.g. "gemv_naive"
    std::string precision;  // weight format, e.g. "fp32", "fp16" (activations noted in docs)
    int64_t M = 0, N = 0;
    int threads = 1;
    TimingStats t;
    double flops = 0;       // useful FLOPs per call (2*M*N for GEMV)
    double bytes = 0;       // compulsory DRAM bytes per call (model, not measured)
};

// CSV columns (fixed - analysis scripts depend on this order):
// timestamp,kernel,precision,M,N,threads,median_ns,min_ns,max_ns,gflops,gbps
const char* csv_header();

// Appends one row; writes the header first if the file is new/empty.
// gflops = flops/median_ns ; gbps = bytes/median_ns (both from the median).
void append_csv(const std::string& path, const ResultRow& r);

// Human-readable one-liner to stdout.
void print_row(const ResultRow& r);

std::string iso_timestamp();

}  // namespace bb
