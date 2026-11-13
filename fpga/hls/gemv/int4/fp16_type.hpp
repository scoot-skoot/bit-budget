#pragma once
#ifdef __VITIS_HLS__
    # include <hls_half.h>
    using fp16_t = half;
#else
    using fp16_t = _Float16; // GCC/Clang on x86-64, for local C sim
#endif
