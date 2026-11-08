cmake_minimum_required(VERSION 3.16)
project(bit_budget_cpu LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS ON)   # gnu++17: needed for _Float16 on GCC/Clang

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type" FORCE)
endif()

option(BB_NATIVE "Compile with -march=native (tune for THIS machine; record CPU model in results!)" ON)
option(BB_OPENMP "Enable OpenMP for the --threads option" ON)

set(CMAKE_CXX_FLAGS_RELEASE "-O3")
add_compile_options(-Wall -Wextra)
if(BB_NATIVE)
  add_compile_options(-march=native)
endif()
# Keep the *naive* baseline honest: no auto-vectorization tricks beyond -O3 defaults,
# and no -ffast-math (it would reorder FP sums and change results).

add_executable(gemv_bench
  src/gemv_naive.cpp
  src/gemv_fp16.cpp
  src/harness.cpp
)
target_include_directories(gemv_bench PRIVATE src)

if(BB_OPENMP)
  find_package(OpenMP)
  if(OpenMP_CXX_FOUND)
    target_link_libraries(gemv_bench PRIVATE OpenMP::OpenMP_CXX)
    target_compile_definitions(gemv_bench PRIVATE BB_HAVE_OPENMP=1)
  endif()
endif()

# Record build config in the binary so results can be traced back to flags.
target_compile_definitions(gemv_bench PRIVATE
  BB_BUILD_FLAGS="${CMAKE_CXX_FLAGS_RELEASE} native=${BB_NATIVE}")

# Unit tests (run with ctest)
enable_testing()
add_executable(test_int4 decode/test_int4.cpp)
add_test(NAME int4_decode COMMAND test_int4)
add_executable(test_mxfp4 decode/test_mxfp4.cpp)
add_test(NAME mxfp4_decode COMMAND test_mxfp4)
add_executable(test_nf4 decode/test_nf4.cpp)
add_test(NAME nf4_decode COMMAND test_nf4)
