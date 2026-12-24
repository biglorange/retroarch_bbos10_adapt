# ---------------------------------------------------------------------------
# BlackBerry 10 / QNX Neutrino ARMv7 cross-compilation toolchain
# ---------------------------------------------------------------------------
# Use with:
#   . tools/build/env/qnx.sh
#   cmake -S projects/java -B build-qnx -G Ninja \
#       -DCMAKE_TOOLCHAIN_FILE=tools/build/env/bb10-qnx.cmake
# ---------------------------------------------------------------------------

set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 7.1)
set(CMAKE_SYSTEM_PROCESSOR arm)

# QNX_HOST is exported by tools/build/env/qnx.sh
if(NOT DEFINED ENV{QNX_HOST} OR NOT DEFINED ENV{QNX_TARGET})
	message(FATAL_ERROR
		"QNX_HOST/QNX_TARGET are not set. Source tools/build/env/qnx.sh first.")
endif()

set(QNX_HOST "$ENV{QNX_HOST}")
set(QNX_TARGET "$ENV{QNX_TARGET}")

set(CMAKE_C_COMPILER "${QNX_HOST}/usr/bin/qcc")
set(CMAKE_ASM_COMPILER "${QNX_HOST}/usr/bin/qcc")

# qcc selects the ARMv7 little-endian GCC target through -V.
set(CMAKE_C_FLAGS_INIT "-Vgcc_ntoarmv7le -D_QNX_SOURCE")
set(CMAKE_ASM_FLAGS_INIT "-Vgcc_ntoarmv7le -D_QNX_SOURCE")
set(CMAKE_EXE_LINKER_FLAGS_INIT "-Vgcc_ntoarmv7le")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-Vgcc_ntoarmv7le")

# Search headers and libraries inside the BB10 target sysroot.
set(CMAKE_FIND_ROOT_PATH "${QNX_TARGET}" "${QNX_HOST}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
