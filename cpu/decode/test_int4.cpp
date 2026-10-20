#include "int4.hpp"
#include <cassert>
#include <iostream>

// Small test suite for int4 decoding
int main()
{
    // Assertions to check that values are function correctly for low nibble
    assert(unpack_int4(0x00, 0) == 0);
    assert(unpack_int4(0x07, 0) == 7);
    assert(unpack_int4(0x08, 0) == -8);
    assert(unpack_int4(0x0F, 0) == -1);

    // Check high nibble logic works as expected
    assert(unpack_int4(0x70, 1) == 7);

    // Check that scaling works as expected
    assert(dequant_int4(0x70, 1, 0.5) > 3.5 - 1e-6 && dequant_int4(0x70, 1, 0.5) < 3.5 + 1e-6);

    std::cout << "All INT4 test cases passed.\n";
    return 0;
}