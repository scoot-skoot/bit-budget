#include "hls_half.h"

#define N 64

half fp16_mac(const half a[N], const half b[N]) {
    half acc = 0;
    for (int i = 0; i < N; i++) {
        acc += a[i] * b[i];  // multiply, then accumulate
    }
    return acc;
}
