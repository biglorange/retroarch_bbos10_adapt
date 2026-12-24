#!/usr/bin/env python3
"""Host regression for BB10/QNX LFS64 default configuration and gates."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BC = load_module("bb10_build_config_tested", os.path.join(HERE, "build-config.py"))

PASS = 0
FAIL = 0


def pass_(msg):
    global PASS
    PASS += 1
    print("PASS " + msg)


def fail(msg):
    global FAIL
    FAIL += 1
    print("FAIL " + msg, file=sys.stderr)


def check(cond, msg):
    if cond:
        pass_(msg)
    else:
        fail(msg)


def test_config_resolution():
    for bt in ("release", "debug", "test"):
        cfg = BC.resolve_lfs64("bb10-qnx", bt, None)
        check(cfg["managed"] is True and cfg["lfs64_default"] is True,
              "BB10/QNX %s defaults LFS64 ON" % bt)
        check(cfg["lfs64_enabled"] is True and cfg["extra_cflags"] == "-D_FILE_OFFSET_BITS=64",
              "BB10/QNX %s effective LFS64 flags" % bt)
        check(cfg["release_eligible"] is True and cfg["diagnostic_no_lfs64"] is False,
              "BB10/QNX %s is release eligible" % bt)

    off = BC.resolve_lfs64("bb10-qnx", "release", "off32")
    check(off["lfs64_enabled"] is False and off["extra_cflags"] == "",
          "explicit diagnostic off32 disables LFS64 flag")
    check(off["diagnostic_no_lfs64"] is True and off["release_eligible"] is False,
          "explicit off32 is diagnostic and not release eligible")

    for alias in ("release-lfs64", "off64"):
        cfg = BC.resolve_lfs64("bb10-qnx", "release", alias)
        check(cfg["lfs64_enabled"] is True and cfg["extra_cflags"] == "-D_FILE_OFFSET_BITS=64",
              "alias %s has LFS64 enabled" % alias)
    rel = BC.resolve_lfs64("bb10-qnx", "release", "release")
    alias = BC.resolve_lfs64("bb10-qnx", "release", "release-lfs64")
    check(all(rel[k] == alias[k] for k in
              ("lfs64_enabled", "lfs64_config", "extra_cflags",
               "release_eligible", "canonical_variant")),
          "release-lfs64 alias config matches canonical release")

    for plat in ("linux-host", "darwin", "windows"):
        cfg = BC.resolve_lfs64(plat, "release", None)
        check(cfg["managed"] is False and cfg["lfs64_enabled"] is None
              and cfg["extra_cflags"] == "" and cfg["release_eligible"] is None,
              "non-BB10 platform %s keeps native configuration" % plat)

    try:
        BC.resolve_lfs64("bb10-qnx", "release", "bogus")
        fail("invalid variant accepted by build-config")
    except ValueError:
        pass_("invalid variant rejected by build-config")
    try:
        BC.resolve_lfs64("bb10-qnx", "profile", None)
        fail("invalid build type accepted by build-config")
    except ValueError:
        pass_("invalid build type rejected by build-config")


def prepare_manifest_out(out):
    for rel in ("cores/RetroArch",
                "cores/vmrp_libretro_qnx.so",
                "cores/vmrp_libretro_qnx-nomidi.so",
                "cores/nano_j2me_libretro_qnx.so",
                "cores/squirreljme_libretro_qnx.so",
                "test.bar"):
        path = os.path.join(out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(b"test-artifact\n")


def run_manifest(out, mode, variant, extra=None):
    prepare_manifest_out(out)
    cmd = [
        sys.executable, os.path.join(HERE, "write-manifest.py"),
        "--root", ROOT, "--out", out, "--timestamp", "test",
        "--mode", mode, "--bar", os.path.join(out, "test.bar"),
        "--bar-version", "1.3.6.3", "--retroarch-variant", variant,
        "--participating", "retroarch,java,mrp",
    ]
    if extra:
        cmd.extend(extra)
    return subprocess.run(cmd, capture_output=True, text=True)


def test_manifest_gate():
    os.makedirs("/tmp/opencode", exist_ok=True)
    work = tempfile.mkdtemp(prefix="bb10-manifest-defaults-", dir="/tmp/opencode")
    try:
        out = os.path.join(work, "diag")
        p = run_manifest(out, "build", "off32")
        if p.returncode != 0:
            fail("diagnostic manifest build failed: " + p.stderr)
            return
        m = json.load(open(os.path.join(out, "manifests", "build-latest.json")))
        bc = m["build_configuration"]
        check(bc["lfs64_enabled"] is False and bc["lfs64_config"] == "diagnostic-off",
              "manifest records diagnostic LFS64 OFF")
        check(bc["diagnostic_no_lfs64"] is True and bc["release_eligible"] is False,
              "manifest marks off32 diagnostic and not release eligible")
        check(m["sources"]["retroarch"]["build_configuration"]["lfs64_enabled"] is False,
              "manifest retroarch source build configuration records LFS64 OFF")
        check(m["validation"]["lfs64_release_gate"] == "FAIL",
              "diagnostic manifest LFS64 release gate is FAIL")
        check(m["status"] == "DIAGNOSTIC_NO_LFS64_NOT_RELEASE",
              "diagnostic manifest status is marked NOT_RELEASE")

        out_rel = os.path.join(work, "rel")
        p = run_manifest(out_rel, "build", "release")
        if p.returncode != 0:
            fail("canonical release manifest build failed: " + p.stderr)
        else:
            m = json.load(open(os.path.join(out_rel, "manifests", "build-latest.json")))
            bc = m["build_configuration"]
            check(bc["lfs64_enabled"] is True and bc["release_eligible"] is True,
                  "manifest canonical release records LFS64 ON and release eligible")
            check(m["validation"]["lfs64_release_gate"] == "PASS",
                  "canonical release manifest LFS64 gate PASS")
            check(bc["retroarch_variant"] == "release",
                  "manifest defaults to release variant")

        for alias in ("release-lfs64", "off64"):
            out_alias = os.path.join(work, "alias-" + alias)
            p = run_manifest(out_alias, "build", alias)
            if p.returncode != 0:
                fail("manifest alias %s build failed: %s" % (alias, p.stderr))
            else:
                m = json.load(open(os.path.join(out_alias, "manifests", "build-latest.json")))
                bc = m["build_configuration"]
                check(bc["retroarch_variant"] == alias
                      and bc["lfs64_enabled"] is True
                      and bc["release_eligible"] is True,
                      "manifest records LFS64-enabled alias %s" % alias)
                check(m["validation"]["lfs64_release_gate"] == "PASS",
                      "manifest alias %s release gate PASS" % alias)

        p = run_manifest(os.path.join(work, "bad-release"), "release", "off32")
        check(p.returncode != 0 and "not allowed in a normal release build" in p.stderr,
              "release-mode manifest gate rejects diagnostic off32")

        p = run_manifest(os.path.join(work, "bad-source"), "build", "release",
                         ["--source", "retroarch=/nonexistent/path"])
        check(p.returncode != 0 and "source retroarch" in p.stderr,
              "write-manifest rejects invalid source override")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    test_config_resolution()
    test_manifest_gate()
    print("BUILD_DEFAULTS_TEST: %d passed, %d failed" % (PASS, FAIL))
    if FAIL:
        print("BUILD_DEFAULTS_FAIL")
        return 1
    print("BUILD_DEFAULTS_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
