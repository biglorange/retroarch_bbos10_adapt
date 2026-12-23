# Strict C99 GCC9 host CMake test (no gnu11 rewrite; expected to fail on
# the image's patched QNX stdint.h).
set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 7.1)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_C_COMPILER /home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217/scripts/gcc9_host_gcc.sh)
set(CMAKE_ASM_COMPILER /home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217/scripts/gcc9_host_gcc.sh)
set(CMAKE_C_FLAGS_INIT "-D_QNX_SOURCE")
set(CMAKE_ASM_FLAGS_INIT "-D_QNX_SOURCE")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
set(CMAKE_FIND_ROOT_PATH
    "/home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217/docker/sw7ft/root/qnx800"
    "/home/orange/Work/00_Code/01_BB10/ra136-adapt/work/toolchain-compare-20261217/docker/sw7ft/root/bbndk/target_10_3_1_995/qnx6")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
