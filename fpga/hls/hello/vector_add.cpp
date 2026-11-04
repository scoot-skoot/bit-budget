#define N 64

void vector_add(const float a[N], const float b[N], float out[N]) {
    for (int i = 0; i < N; i++) {
        out[i] = a[i] + b[i];
    }
}
