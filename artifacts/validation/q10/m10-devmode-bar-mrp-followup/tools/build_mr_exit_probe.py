#!/usr/bin/env python3
"""Build the M10 br_mr_exit fixture from the unmodified shared cfunction.ext.

This is a test-only fixture. It patches a copy of cfunction.ext so that its
mr_c_function_load entry (CODE_ADDRESS+8) first calls guest API mr_table[0xD8]
(mr_exit -> bridge br_mr_exit), checks that R0 == MR_SUCCESS (0), then resumes
the original loader instruction stream. No production source or real content is
modified. Usage: build_mr_exit_probe.py SRC_CFUNCTION_EXT OUT_EXT
"""
import struct
import sys

src, out = sys.argv[1], sys.argv[2]
b = bytearray(open(src, "rb").read())
assert b[:8] == b"MRPGCMAP", "unexpected runtime cfunction.ext header"
base = 0x80000
stub_off = len(b)
stub_addr = base + stub_off
insns = []

def emit(w):
    insns.append(w)

# Save argument/registers and caller link register.
emit(0xE92D503F)          # push {r0-r5, ip, lr}
emit(0)                   # ldr r0, [pc, #literal] (patched below)
emit(0xE5900000)          # ldr r0, [r0]            ; mr_table pointer from CODE_ADDRESS
emit(0xE59010D8)          # ldr r1, [r0, #0xD8]     ; mr_table[0xD8] = mr_exit hook
emit(0xE12FFF31)          # blx r1                  ; enters bridge br_mr_exit
emit(0xE3500000)          # cmp r0, #0              ; expect MR_SUCCESS
emit(0)                   # bne fail (patched below)
emit(0xE8BD503F)          # pop {r0-r5, ip, lr}
emit(0xE92D4038)          # push {r3, r4, r5, lr}   ; original instruction at 0x80008
emit(0)                   # b 0x8000c (patched below)
lit_idx = len(insns)
emit(0x00080000)          # literal: CODE_ADDRESS
fail_idx = len(insns)
emit(0xE7F000F0)          # udf #0: deliberate fault if return != MR_SUCCESS

# PC-relative literal for ldr at stub+4.
literal_off = (stub_addr + lit_idx * 4) - (stub_addr + 4 + 8)
assert 0 <= literal_off < 4096
insns[1] = 0xE59F0000 | literal_off
# bne fail.
insn_addr = stub_addr + 6 * 4
disp = ((stub_addr + fail_idx * 4) - (insn_addr + 8)) >> 2
insns[6] = 0x1A000000 | (disp & 0xFFFFFF)
# b back to original second instruction at 0x8000c.
insn_addr = stub_addr + 9 * 4
disp = ((0x8000C) - (insn_addr + 8)) >> 2
insns[9] = 0xEA000000 | (disp & 0xFFFFFF)
# Replace original mr_c_function_load entry with branch to appended stub.
disp = (stub_addr - (0x80008 + 8)) >> 2
b[8:12] = struct.pack("<I", 0xEA000000 | (disp & 0xFFFFFF))
for w in insns:
    b += struct.pack("<I", w)
open(out, "wb").write(b)
print("stub_addr=0x%X out=%s size=%d" % (stub_addr, out, len(b)))
