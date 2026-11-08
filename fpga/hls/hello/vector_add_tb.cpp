#include <stdio.h>

#define N 64

void vector_add(const float a[N], const float b[N], float out[N]);

int main() {
    float a[N], b[N], out[N];
    for (int i = 0; i < N; i++) {
        a[i] = i;
        b[i] = 2 * i;
    }

    vector_add(a, b, out);

    int errors = 0;
    for (int i = 0; i < N; i++) {
        if (out[i] != a[i] + b[i]) {
            printf("Mismatch at %d: got %f\n", i, out[i]);
            errors++;
        }
    }

    if (errors == 0) printf("PASS\n");
    else printf("FAIL: %d errors\n", errors);
    return errors;  // 0 means pass; HLS treats nonzero as a failed test
}
