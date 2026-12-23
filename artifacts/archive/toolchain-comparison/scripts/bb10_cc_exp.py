#!/usr/bin/env python3
"""Experiment wrapper around XIAZY bb10-cc: drop qcc-only -V<target> option
so existing QNX Makefile/CMake command lines can drive bb10-cc in isolation."""
import subprocess
import sys

args = [a for a in sys.argv[1:] if not a.startswith("-Vgcc_ntoarmv7le")]
sys.exit(subprocess.call(["/usr/local/bin/bb10-cc"] + args))
