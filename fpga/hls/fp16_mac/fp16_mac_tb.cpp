#include <stdio.h>
#include "hls_half.h"

#define N 64

half fp16_mac(const half a[N], const half b[N]);

int main() {
    half a[N], b[N];
    float expected = 0;
    for (int i = 0; i < N; i++) {
        a[i] = 0.5f;
        b[i] = i / 8.0f;
        expected += (float)a[i] * (float)b[i];
    }

    float got = (float)fp16_mac(a, b);
    printf("expected %f, got %f\n", expected, got);  // expected is 126

    // Exact check works here: multiples of 1/16 up to 126 fit exactly in FP16.
    if (got != expected) {
        printf("FAIL\n");
        return 1;
    }
    printf("PASS\n");
    return 0;
}
