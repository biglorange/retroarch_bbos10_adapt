#!/usr/bin/env python3
"""Experimental qcc wrapper: replace -O2 in VMRP Makefile with chosen flag,
optionally append -flto for link+compile. Used only in isolated experiment."""
import os
import subprocess
import sys

opt = os.environ.get("EXP_OPT", "O2")      # O0/O2/O3/Os/flto
args = sys.argv[1:]
out = []
for a in args:
    if a == "-O2":
        if opt == "flto":
            out += ["-O2", "-flto"]
        else:
            out.append("-" + opt)
    else:
        out.append(a)
sys.exit(subprocess.call(["qcc"] + out))
