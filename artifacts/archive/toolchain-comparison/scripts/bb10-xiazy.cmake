# Experimental CMake toolchain file for XIAZY container; mirrors project
# bb10-qnx.cmake settings but drives bb10-cc (qcc absent in the image).
set(CMAKE_SYSTEM_NAME QNX)
set(CMAKE_SYSTEM_VERSION 7.1)
set(CMAKE_SYSTEM_PROCESSOR armv7)
set_property(GLOBAL PROPERTY TARGET_SUPPORTS_SHARED_LIBS TRUE)

set(CMAKE_C_COMPILER /exp/scripts/bb10_cc_exp.py)
set(CMAKE_ASM_COMPILER /exp/scripts/bb10_cc_exp.py)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
set(CMAKE_C_STANDARD_LIBRARIES "-lc")

set(CMAKE_AR /opt/bb10-toolchain/bin/arm-unknown-nto-qnx6.5.0eabi-ar CACHE FILEPATH "")
set(CMAKE_RANLIB /opt/bb10-toolchain/bin/arm-unknown-nto-qnx6.5.0eabi-ranlib CACHE FILEPATH "")

