#include "harness.hpp"

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <ctime>
#include <fstream>
#include <stdexcept>

namespace bb {

TimingStats time_kernel(const std::function<void()>& fn, int warmup, int reps) {
    if (reps < 1) throw std::invalid_argument("reps must be >= 1");
    for (int i = 0; i < warmup; ++i) fn();

    std::vector<double> ns(static_cast<size_t>(reps));
    for (int i = 0; i < reps; ++i) {
        auto t0 = std::chrono::steady_clock::now();
        fn();
        auto t1 = std::chrono::steady_clock::now();
        ns[static_cast<size_t>(i)] =
            std::chrono::duration<double, std::nano>(t1 - t0).count();
    }
    std::sort(ns.begin(), ns.end());
    TimingStats s;
    s.reps = reps;
    s.min_ns = ns.front();
    s.max_ns = ns.back();
    size_t n = ns.size();
    s.median_ns = (n % 2) ? ns[n / 2] : 0.5 * (ns[n / 2 - 1] + ns[n / 2]);
    return s;
}

const char* csv_header() {
    return "timestamp,kernel,precision,M,N,threads,median_ns,min_ns,max_ns,gflops,gbps";
}

std::string iso_timestamp() {
    std::time_t now = std::time(nullptr);
    std::tm tm{};
    localtime_r(&now, &tm);
    char buf[40];
    std::strftime(buf, sizeof buf, "%Y-%m-%dT%H:%M:%S%z", &tm);
    return buf;
}

void append_csv(const std::string& path, const ResultRow& r) {
    bool need_header = true;
    {
        std::ifstream in(path, std::ios::binary | std::ios::ate);
        if (in && in.tellg() > 0) need_header = false;
    }
    std::ofstream out(path, std::ios::app);
    if (!out) throw std::runtime_error("cannot open CSV for append: " + path);
    if (need_header) out << csv_header() << "\n";
    char line[512];
    std::snprintf(line, sizeof line, "%s,%s,%s,%lld,%lld,%d,%.1f,%.1f,%.1f,%.4f,%.4f",
                  iso_timestamp().c_str(), r.kernel.c_str(), r.precision.c_str(),
                  static_cast<long long>(r.M), static_cast<long long>(r.N), r.threads,
                  r.t.median_ns, r.t.min_ns, r.t.max_ns,
                  r.flops / r.t.median_ns, r.bytes / r.t.median_ns);
    out << line << "\n";
}

void print_row(const ResultRow& r) {
    std::printf("%-12s %-5s M=%-6lld N=%-6lld thr=%-2d median=%10.1f ns  min=%10.1f  max=%10.1f"
                "  %7.3f GFLOP/s  %7.3f GB/s  (AI=%.3f FLOP/B)\n",
                r.kernel.c_str(), r.precision.c_str(), static_cast<long long>(r.M),
                static_cast<long long>(r.N), r.threads, r.t.median_ns, r.t.min_ns, r.t.max_ns,
                r.flops / r.t.median_ns, r.bytes / r.t.median_ns, r.flops / r.bytes);
}

}  // namespace bb
