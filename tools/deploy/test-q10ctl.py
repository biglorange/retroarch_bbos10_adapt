#!/usr/bin/env python3
"""Offline tests for q10ctl profile identity, layout, parameters and boundaries.

No network/device access: SSH/subprocess calls are replaced with local stubs.
"""
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q10CTL_PATH = HERE / "q10ctl"
ROOT = HERE.parent.parent

PASS = 0
FAIL = 0


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print("PASS " + name)
    else:
        FAIL += 1
        print("FAIL " + name + (": " + str(detail) if detail else ""))


def load_module(name, env=None):
    old = {}
    if env:
        for key, value in env.items():
            old[key] = os.environ.get(key)
            os.environ[key] = value
    try:
        loader = importlib.machinery.SourceFileLoader(name, str(Q10CTL_PATH))
        spec = importlib.util.spec_from_loader(name, loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        return mod
    finally:
        if env:
            for key, value in old.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def main():
    mod = load_module("q10ctl_test_main")
    cur = mod.CURRENT_PROFILE
    legacy = mod.LEGACY_1_0_2_PROFILE

    # Log selection is deterministic and read-only: newest timestamped name
    # wins numerically; fixed legacy name is only a fallback; no entry => missing.
    entries = [
        {"path": cur["log_dir"] + "/log", "name": "log", "cksum": 1, "size": 2},
        {"path": cur["log_dir"] + "/retroarch-20261224-100000-10.log",
         "name": "retroarch-20261224-100000-10.log", "cksum": 3, "size": 4},
        {"path": cur["log_dir"] + "/retroarch-20261224-120000-9.log",
         "name": "retroarch-20261224-120000-9.log", "cksum": 5, "size": 6},
        {"path": cur["log_dir"] + "/retroarch-20261224-120000-10.log",
         "name": "retroarch-20261224-120000-10.log", "cksum": 7, "size": 8},
        {"path": cur["log_dir"] + "/retroarch-20261224-120000-10-2.log",
         "name": "retroarch-20261224-120000-10-2.log", "cksum": 9, "size": 10},
        {"path": cur["log_dir"] + "/retroarch-20261224-120000-10-10.log",
         "name": "retroarch-20261224-120000-10-10.log", "cksum": 11, "size": 12},
        {"path": cur["log_dir"] + "/../secret/retroarch-20261224-130000-1.log",
         "name": "retroarch-20261224-130000-1.log", "cksum": 13, "size": 14},
    ]
    check("selects newest numeric timestamp/PID/collision log",
          mod.select_log_entry(entries)["name"] == "retroarch-20261224-120000-10-10.log")
    check("ignores log entry outside profile log directory",
          mod.select_log_entry(entries)["path"].startswith(cur["log_dir"] + "/"))
    check("selects legacy fixed log only as fallback",
          mod.select_log_entry([entries[0]])["name"] == "log")
    check("no log candidate -> None", mod.select_log_entry([]) is None)
    bad_traversal = [{"path": cur["log_dir"] + "/sub/retroarch-20261224-120000-1.log",
                      "name": "retroarch-20261224-120000-1.log", "cksum": 1, "size": 2}]
    check("nested/outside log path is never selected",
          mod.select_log_entry(bad_traversal) is None)

    # Current 1.3.6.3 identity and layout.
    check("current profile is default", mod.PROFILE is cur)
    check("current profile name", cur["name"] == "retroarch-1.3.6.3", cur["name"])
    check("current package id", cur["package_id"] == "gYABgCVlRf6IPt9rEjoC-3ISxas")
    check("current app id", cur["app_id"] == "com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas")
    check("current version", cur["version"] == "1.3.6.3")
    check("current app dir", cur["app_dir"] == "/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas")
    check("current core path",
          cur["core_path"] == "/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/cores/vmrp_libretro_qnx.so",
          cur["core_path"])
    check("current config path", cur["config_path"] == "/accounts/1000/shared/misc/retroarch/retroarch.cfg")
    check("current log directory",
          cur["log_dir"] == "/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs")
    check("current profile has no fixed log filename", "log_path" not in cur)
    check("legacy profile has no fixed default log path", "log_path" not in legacy)

    # Legacy values are explicit reference only, never the default.
    check("legacy profile retained as non-default", legacy["name"] == "legacy-1.0.2" and cur is not legacy)
    check("legacy app id is not current", legacy["app_id"] != cur["app_id"])
    check("old core cksum not used as current expectation",
          cur["expected_core_cksum"] is None and cur["expected_core_size"] is None)
    cksum, size, source = mod.expected_core_identity()
    check("current expected core computed from local artifact",
          (cksum, size) == (2095846700, 307122) and source.endswith("artifacts/cores/vmrp_libretro_qnx.so"),
          (cksum, size, source))
    check("posix checksum matches known core", mod.posix_cksum(b"") == 4294967295)

    # DEVICE_TMP is gone and docs/script claim no device writes.
    check("DEVICE_TMP removed", not hasattr(mod, "DEVICE_TMP"))
    check("probe script has no temporary device path", "/tmp/q10_capture" not in mod.PROBE_SCRIPT)
    doc_norm = re.sub(r"\s+", " ", (mod.__doc__ or ""))
    check("script docstring documents launch write boundary and generic tool rule",
          "application-private one-shot launch request" in doc_norm
          and "no per-game paths/coordinates/scripts are embedded" in doc_norm)
    check("status log missing is explicit when no candidate", mod.select_log_entry([]) is None)

    # Only allowed environment overrides have effect; sensitive/path/profile settings stay fixed.
    hostile = {
        "Q10_USER": "attacker",
        "Q10_KEY": "/tmp/attacker.ppk",
        "Q10_HOSTKEY": "SHA256:attacker",
        "Q10_HOSTS": "evil.example",
        "Q10_HOST": "evil.example",
        "Q10_APP_ID": "com.evil",
        "Q10_APP_DATA": "/tmp/evil",
        "Q10_PROFILE": "legacy-1.0.2",
        "PLINK": "/tmp/fake-plink",
        "PSCP": "/tmp/fake-pscp",
        "Q10_MAX_LOG_BYTES": "12345",
    }
    mod2 = load_module("q10ctl_test_env", hostile)
    check("host key cannot be overridden", mod2.HOSTKEY == "SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU")
    check("ssh user cannot be overridden", mod2.SSH_USER == "root")
    check("key path cannot be overridden", str(mod2.DEFAULT_KEY).endswith("q10-root/keys/id_rsa.ppk"))
    check("fixed probes unchanged", mod2.ADDRESSES == ["192.168.123.108", "169.254.0.1", "100.74.248.99"])
    check("profile cannot be overridden", mod2.PROFILE is mod2.CURRENT_PROFILE)
    check("allowed PLINK override works", mod2.PLINK == "/tmp/fake-plink")
    check("allowed PSCP override works", mod2.PSCP == "/tmp/fake-pscp")
    check("allowed log cap override works", mod2.MAX_LOG_BYTES == 12345)
    mod3 = load_module("q10ctl_test_env_zero", {"Q10_MAX_LOG_BYTES": "0"})
    check("zero log cap is explicitly allowed (trimming disabled)", mod3.MAX_LOG_BYTES == 0)
    import subprocess
    env = dict(os.environ)
    env["Q10_MAX_LOG_BYTES"] = "not-a-number"
    proc = subprocess.run([sys.executable, str(Q10CTL_PATH), "--help"],
                          env=env, capture_output=True, text=True, timeout=10)
    check("invalid Q10_MAX_LOG_BYTES fails closed with clear error",
          proc.returncode == 2 and "Q10_MAX_LOG_BYTES" in proc.stderr
          and "Traceback" not in proc.stderr, proc.stderr)
    env["Q10_MAX_LOG_BYTES"] = "-1"
    proc_neg = subprocess.run([sys.executable, str(Q10CTL_PATH), "--help"],
                              env=env, capture_output=True, text=True, timeout=10)
    check("negative Q10_MAX_LOG_BYTES fails closed with clear error",
          proc_neg.returncode == 2 and "Q10_MAX_LOG_BYTES" in proc_neg.stderr
          and "Traceback" not in proc_neg.stderr, proc_neg.stderr)

    # Fake probe result for current profile.
    captured = {}
    old_run = mod.run_plink

    def fake_run_plink(host, remote_cmd, stdin_data=None, timeout=30):
        captured["host"] = host
        captured["script"] = stdin_data
        out = (
            "Q10CTL_BEGIN\n"
            "HOSTNAME=q10-test\n"
            "CORE_EXISTS=1\n"
            "CORE_CKSUM=2095846700 307122\n"
            "CFG_EXISTS=1\n"
            "CFG_CKSUM=111 222\n"
            "CFG_SHA256=abc123\n"
            "CFG_KEY=menu_driver = \"glui\"\n"
            "LOG_DIR_EXISTS=1\n"
            "LOG_ENTRY=" + cur["log_dir"] + "/log|10 20\n"
            "LOG_ENTRY=" + cur["log_dir"] + "/retroarch-20261224-120000-123.log|333 444\n"
            "RA_PROC=123 RetroArch\n"
            "Q10CTL_END\n"
        )
        return 0, out, ""

    try:
        mod.run_plink = fake_run_plink
        status = mod.build_status({"host": "192.168.123.108", "hostname": "q10-test"})
        check("status records current profile", status["profile"]["app_id"] == cur["app_id"])
        check("probe uses current core/config/log-dir paths",
              cur["core_path"] in captured["script"] and cur["config_path"] in captured["script"]
              and cur["log_dir"] in captured["script"])
        check("probe does not use old app id", legacy["app_id"] not in captured["script"])
        check("current core match PASS", status["core"]["match"] is True and status["checks"]["core"] == "ok")
        check("status core path is current", status["core"]["path"] == cur["core_path"])
        check("status config path is current", status["config"]["path"] == cur["config_path"])
        check("status log selects current timestamped file",
              status["logs"]["path"] == cur["log_dir"] + "/retroarch-20261224-120000-123.log"
              and status["logs"]["cksum"] == 333 and status["logs"]["size"] == 444
              and status["checks"]["logs"] == "ok")
        check("status screenshot capability is available", status["checks"]["screenshot"] == "available"
              and "screen_read_display" in status["screenshot_tool"].get("method", ""))
        check("status process detection", status["retroarch"]["pid"] == 123 and status["retroarch"]["running"])

        mod.run_plink = lambda *a, **k: (0, (
            "Q10CTL_BEGIN\nHOSTNAME=q10-test\nCORE_EXISTS=1\nCORE_CKSUM=2536367622 300204\n"
            "CFG_EXISTS=1\nCFG_CKSUM=1 2\nLOG_DIR_EXISTS=1\n"
            "LOG_ENTRY=" + cur["log_dir"] + "/log|3 4\nQ10CTL_END\n"), "")
        status_old = mod.build_status({"host": "192.168.123.108"})
        check("old 1.0.2 core cksum is mismatch", status_old["core"]["match"] is False
              and status_old["checks"]["core"] == "mismatch")
        check("legacy fixed log fallback recognized",
              status_old["logs"]["path"] == cur["log_dir"] + "/log")

        mod.run_plink = lambda *a, **k: (0, (
            "Q10CTL_BEGIN\nHOSTNAME=q10-test\nCORE_EXISTS=1\nCORE_CKSUM=2095846700 307122\n"
            "CFG_EXISTS=1\nCFG_CKSUM=1 2\nLOG_DIR_EXISTS=1\nQ10CTL_END\n"), "")
        status_nolog = mod.build_status({"host": "192.168.123.108"})
        check("no log candidate -> logs missing (no guessing)",
              status_nolog["logs"]["path"] is None and status_nolog["checks"]["logs"] == "missing")
        with tempfile.TemporaryDirectory() as td:
            check("pull_log without candidate fails closed",
                  mod.pull_log("192.168.123.108", Path(td), remote_path=None)["ok"] is False)
            check("pull_log rejects path outside profile log directory",
                  mod.pull_log("192.168.123.108", Path(td),
                               remote_path=cur["log_dir"] + "/../secret/retroarch-20261224-120000-1.log")["ok"] is False)
        bad_profile = dict(cur)
        bad_profile["log_dir"] = cur["log_dir"] + "'quoted"
        try:
            mod._probe_script(bad_profile)
            invalid_rejected = False
        except ValueError:
            invalid_rejected = True
        check("probe rejects unsafe profile path", invalid_rejected)

        # _archive writes profile metadata and uses the selected remote log path.
        with tempfile.TemporaryDirectory() as td:
            old_runs = mod.TEST_RUNS_DIR
            old_full = mod.full_status
            old_pull = mod.pull_log
            old_stdout = sys.stdout
            old_emit = mod.emit
            try:
                mod.TEST_RUNS_DIR = Path(td) / "test-runs"
                remote_log = cur["log_dir"] + "/retroarch-20261224-120000-123.log"
                status_ok = {"ok": True, "profile": mod.profile_identity(),
                             "logs": {"path": remote_log}}
                mod.full_status = lambda: (status_ok, True, {"host": "192.168.123.108"})
                called = {}

                def fake_pull(host, run_dir, profile=None, remote_path=None):
                    called["remote_path"] = remote_path
                    (run_dir / "logs").mkdir(parents=True, exist_ok=True)
                    (run_dir / "logs" / "log").write_text("device log\n")
                    return {"ok": True, "remote_path": remote_path, "status": "ok"}

                mod.pull_log = fake_pull
                mod.emit = lambda result, as_json: print(json.dumps(result))
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = mod._archive(types.SimpleNamespace(label="unit-test", json=True),
                                      "collect-logs", False)
                result = json.loads(buf.getvalue())
                meta = json.loads((Path(result["run_dir"]) / "meta.json").read_text())
                check("_archive uses selected log path", called.get("remote_path") == remote_log)
                check("_archive success and profile metadata",
                      rc == 0 and result.get("ok") is True
                      and meta.get("profile", {}).get("app_id") == cur["app_id"]
                      and meta.get("kind") == "collect-logs" and meta.get("label") == "unit-test")
                check("_archive wrote SHA256SUMS and archived log",
                      (Path(result["run_dir"]) / "SHA256SUMS").is_file()
                      and (Path(result["run_dir"]) / "logs" / "log").is_file())
            finally:
                mod.TEST_RUNS_DIR = old_runs
                mod.full_status = old_full
                mod.pull_log = old_pull
                mod.emit = old_emit
                sys.stdout = old_stdout

        # Missing local expected artifact => unverified, not a false match.
        profile_missing = dict(cur)
        profile_missing["expected_core_local"] = "artifacts/cores/does-not-exist.so"
        mod.run_plink = fake_run_plink
        status_unverified = mod.build_status({"host": "192.168.123.108"}, profile=profile_missing)
        check("missing expected artifact fails closed as unverified",
              status_unverified["core"]["match"] is None and status_unverified["checks"]["core"] == "unverified")
    finally:
        mod.run_plink = old_run

    # SSH command construction keeps pinned host key and never accepts unknown keys.
    with tempfile.TemporaryDirectory() as td:
        key = Path(td) / "id_rsa.ppk"
        key.write_text("dummy")
        old_key = mod.DEFAULT_KEY
        old_subproc = mod.subprocess.run
        seen = {}

        def fake_subproc(cmd, **kwargs):
            seen["cmd"] = cmd
            return type("P", (), {"returncode": 0, "stdout": "ok\n", "stderr": ""})()

        try:
            mod.DEFAULT_KEY = key
            mod.subprocess.run = fake_subproc
            rc, out, err = mod.run_plink("192.168.123.108", "echo ok")
            cmd = seen["cmd"]
            check("plink result returned", rc == 0 and out == "ok\n")
            check("plink uses batch mode", "-batch" in cmd)
            check("plink uses pinned hostkey", "-hostkey" in cmd and cmd[cmd.index("-hostkey") + 1] == mod.HOSTKEY)
            check("plink uses configured key and root user",
                  "-i" in cmd and cmd[cmd.index("-i") + 1] == str(key)
                  and cmd[cmd.index("-i") + 2] == "root@192.168.123.108")
            check("plink command has no disabled hostkey option",
                  not any("-hostkey" in x and "no" in x.lower() for x in cmd))

            # pull_log uses the selected device log path and preserves batch/hostkey.
            def fake_pull_subproc(cmd, **kwargs):
                seen["pull_cmd"] = cmd
                Path(cmd[-1]).parent.mkdir(parents=True, exist_ok=True)
                Path(cmd[-1]).write_bytes(b"device log\n")
                return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()

            mod.subprocess.run = fake_pull_subproc
            run_dir = Path(td) / "run-1"
            remote_log = cur["log_dir"] + "/retroarch-20261224-120000-123.log"
            res = mod.pull_log("192.168.123.108", run_dir, remote_path=remote_log)
            pull_cmd = seen["pull_cmd"]
            check("pull_log uses discovered remote log path",
                  res.get("ok") is True and res.get("remote_path") == remote_log
                  and any(remote_log in x for x in pull_cmd))
            check("pscp uses batch and pinned hostkey",
                  "-batch" in pull_cmd and "-hostkey" in pull_cmd
                  and pull_cmd[pull_cmd.index("-hostkey") + 1] == mod.HOSTKEY)
        finally:
            mod.DEFAULT_KEY = old_key
            mod.subprocess.run = old_subproc

    # ------------------------------------------------------------------
    # Runtime performance collection (live / finalize) offline tests
    # ------------------------------------------------------------------
    import gzip as _gzip
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "cksum.bin"
        data = (b"abc123" * 5000) + b"tail"
        p.write_bytes(data)
        check("streaming cksum file matches byte cksum",
              mod.posix_cksum_file(p) == mod.posix_cksum(data))

    for line, want in [
        ("RetroArch [ERROR] :: failed to load core", "error"),
        ("Process 123 (RetroArch) terminated SIGSEGV code=1 fltno=11", "error"),
        ("RetroArch [WARN] :: something odd", "warn"),
        ("RetroArch [INFO] :: Loading dynamic libretro core from: \"/x/vmrp.so\"", "lifecycle"),
        ("RetroArch [INFO] :: 正在加载内容文件: /x/game.mrp", "lifecycle"),
        ("VMRP: startVmrp enter", "lifecycle"),
        ("RetroArch [INFO] :: FPS 60", "performance"),
        ("RetroArch [INFO] :: Remaps: no game-specific remap found at x", None),
        ("initVmrp: bridge_init start", None),
        ("random debug line", None),
    ]:
        check("live filter %r -> %s" % (line, want), mod.classify_live_line(line) == want,
              mod.classify_live_line(line))

    def make_live_bytes(nonce, fields, data=b""):
        f = dict(fields)
        f["DATA_LEN"] = str(len(data))
        pre = "Q10CTL_LIVE_BEGIN\n" + "".join("%s=%s\n" % (k, v) for k, v in f.items())
        return (pre + "Q10CTL_DATA_BEGIN_%s\n" % nonce).encode() + data + \
            ("\nQ10CTL_DATA_END_%s\nQ10CTL_LIVE_END\n" % nonce).encode()

    def base_fields(path, size, offset, data, skipped=0, changed=0, fp="1 256"):
        return {
            "HOSTNAME": "q10-test", "LOG_PATH": path,
            "LOG_NAME": os.path.basename(path) if path else "",
            "LOG_SIZE": str(size), "LOG_MTIME": "123456", "LOG_FIRST_CKSUM": fp,
            "LOG_CHANGED": str(changed), "DATA_OFFSET": str(offset),
            "DATA_SKIPPED": str(skipped), "TOOL_GZIP": "0", "TOOL_TAR": "1",
            "RA_PROC": "123 RetroArch",
        }

    nonce = "abcdef0123456789"
    raw = b"RetroArch [INFO] :: Loading dynamic libretro core from: x\n"
    outb = make_live_bytes(nonce, base_fields(cur["log_dir"] + "/retroarch-20261225-000000-1.log",
                                              len(raw), 0, raw), raw)
    parsed = mod.parse_live_output(outb, nonce)
    check("live response parses exact data bytes and status",
          parsed["data"] == raw and parsed["log_size"] == len(raw)
          and parsed["procs"][0]["pid"] == 123 and parsed["data_offset"] == 0)
    try:
        mod.parse_live_output(outb.replace(b"DATA_LEN=" + str(len(raw)).encode(), b"DATA_LEN=99"), nonce)
        mismatch_rejected = False
    except ValueError:
        mismatch_rejected = True
    check("live response rejects length mismatch", mismatch_rejected)
    try:
        mod.parse_live_output(b"no markers", nonce)
        missing_rejected = False
    except ValueError:
        missing_rejected = True
    check("live response rejects missing markers", missing_rejected)
    try:
        mod.parse_live_output(outb.replace(b"DATA_LEN=" + str(len(raw)).encode(),
                                           b"DATA_LEN=" + str(mod.LIVE_MAX_CHUNK + 1).encode()),
                              nonce)
        oversized_rejected = False
    except ValueError:
        oversized_rejected = True
    check("live response rejects DATA_LEN above max chunk", oversized_rejected)
    try:
        mod.parse_live_output(outb.replace(b"Q10CTL_DATA_END_",
                                           b"extra\nQ10CTL_DATA_END_"), nonce)
        boundary_rejected = False
    except ValueError:
        boundary_rejected = True
    check("live response rejects data beyond declared length", boundary_rejected)
    live_script = mod.build_live_probe_script(mod.PROFILE, 0, "", nonce)
    check("live probe script avoids non-QNX printf",
          not re.search(r"(?<!s)printf\b", live_script) and "echo" in live_script)

    # Incremental state machine: growth, dedupe, partial line, truncation,
    # rotation, missing/reappear, fingerprint replacement, backlog gap.
    log1 = cur["log_dir"] + "/retroarch-20261225-000000-1.log"
    log2 = cur["log_dir"] + "/retroarch-20261225-000000-2.log"
    st = mod.new_live_state("run-u")
    d1 = b"RetroArch [INFO] :: Loading dynamic libretro core from: x\nVMRP: startVmrp enter\nnoise\n"
    rec, ev = mod.update_live_state(st, {
        "procs": [{"pid": 1, "name": "RetroArch"}], "log_path": log1, "log_name": "1.log",
        "log_size": len(d1), "log_mtime": "1", "log_first_cksum": "a 256",
        "log_changed": 1, "data_offset": 0, "data_len": len(d1), "data_skipped": 0,
        "data": d1, "bytes_received": 100,
    }, "run-u", 0, "2026-12-25T00:00:00Z")
    check("live initial poll filters lifecycle and drops noise",
          rec["ok"] and rec["filtered_events"] == 2 and len(ev) == 2
          and st["log"]["offset"] == len(d1) and not rec["resync"],
          (rec, [e["text"] for e in ev]))
    d2 = b"VMRP: loadCode ok\nRetroArch [INFO] :: Loading dynamic libretro core from: x\n"
    rec, ev = mod.update_live_state(st, {
        "procs": [{"pid": 1, "name": "RetroArch"}], "log_path": log1, "log_name": "1.log",
        "log_size": len(d1) + len(d2), "log_mtime": "2", "log_first_cksum": "a 256",
        "log_changed": 0, "data_offset": len(d1), "data_len": len(d2), "data_skipped": 0,
        "data": d2, "bytes_received": 80,
    }, "run-u", 1, "2026-12-25T00:00:10Z")
    check("live growth dedupes repeated line and emits only new event",
          rec["filtered_events"] == 1 and rec["duplicates_suppressed"] == 1
          and ev[0]["text"] == "VMRP: loadCode ok", (rec, ev))
    part1 = b"RetroArch [INFO] :: Version: 1.3"
    part2 = b".6.3\n"
    off = st["log"]["offset"]
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log1, "log_name": "1.log",
        "log_size": off + len(part1), "log_mtime": "3", "log_first_cksum": "a 256",
        "log_changed": 0, "data_offset": off, "data_len": len(part1), "data_skipped": 0,
        "data": part1, "bytes_received": 60,
    }, "run-u", 2, "2026-12-25T00:00:20Z")
    check("live partial line withheld", rec["filtered_events"] == 0 and len(ev) == 0)
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log1, "log_name": "1.log",
        "log_size": off + len(part1) + len(part2), "log_mtime": "4",
        "log_first_cksum": "a 256", "log_changed": 0,
        "data_offset": off + len(part1), "data_len": len(part2), "data_skipped": 0,
        "data": part2, "bytes_received": 40,
    }, "run-u", 3, "2026-12-25T00:00:30Z")
    check("live partial line completed once",
          rec["filtered_events"] == 1 and ev[0]["text"].startswith("RetroArch [INFO] :: Version:"),
          [e["text"] for e in ev])
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": 4,
        "log_mtime": "5", "log_first_cksum": "b 4", "log_changed": 1,
        "data_offset": 0, "data_len": 4, "data_skipped": 0, "data": b"abcd",
        "bytes_received": 30,
    }, "run-u", 4, "2026-12-25T00:00:40Z")
    check("live truncation resyncs without mixing old data",
          rec["action"] == "resync_truncated" and rec["resync"] and len(ev) == 0
          and st["log"]["offset"] == 0 and not st["log"]["seen"], rec)
    newlog = b"RetroArch [INFO] :: Version: 1.3.6.3\n"
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": len(newlog),
        "log_mtime": "6", "log_first_cksum": "c 256", "log_changed": 0,
        "data_offset": 0, "data_len": len(newlog), "data_skipped": 0, "data": newlog,
        "bytes_received": 30,
    }, "run-u", 5, "2026-12-25T00:00:50Z")
    check("live post-truncation reads new content cleanly",
          rec["filtered_events"] == 1 and st["log"]["offset"] == len(newlog), rec)
    rot = b"VMRP: loadCode ok\n"
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log2, "log_name": "2.log", "log_size": len(rot),
        "log_mtime": "7", "log_first_cksum": "d 256", "log_changed": 1,
        "data_offset": 0, "data_len": len(rot), "data_skipped": 0, "data": rot,
        "bytes_received": 30,
    }, "run-u", 6, "2026-12-25T00:01:00Z")
    check("live rotation switches file without concatenation",
          rec["action"] == "resync_rotation" and rec["resync"]
          and st["log"]["path"] == log2 and ev[0]["log_name"] == "2.log", rec)
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": None, "log_name": None, "log_size": 0,
        "log_mtime": "", "log_first_cksum": "", "log_changed": 0,
        "data_offset": 0, "data_len": 0, "data_skipped": 0, "data": b"",
        "bytes_received": 20,
    }, "run-u", 7, "2026-12-25T00:01:10Z")
    check("live log missing state", rec["action"] == "log_missing" and rec["ok"])
    rec, ev = mod.update_live_state(st, {
        "procs": [], "log_path": log2, "log_name": "2.log", "log_size": len(rot),
        "log_mtime": "8", "log_first_cksum": "d 256", "log_changed": 1,
        "data_offset": 0, "data_len": len(rot), "data_skipped": 0, "data": rot,
        "bytes_received": 20,
    }, "run-u", 8, "2026-12-25T00:01:20Z")
    check("live log reappearance resets state",
          rec["action"] == "resync_log_reappeared" and rec["filtered_events"] == 1, rec)
    # replacement same name with identical size/larger and different head fingerprint
    oldblob = b"RetroArch [INFO] :: Version: 1.0\n" + b"A" * 300
    st2 = mod.new_live_state("run-v")
    mod.update_live_state(st2, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": len(oldblob),
        "log_mtime": "1", "log_first_cksum": "e 256", "log_changed": 1,
        "data_offset": 0, "data_len": len(oldblob), "data_skipped": 0,
        "data": oldblob, "bytes_received": 400,
    }, "run-v", 0, "2026-12-25T00:00:00Z")
    newblob = b"RetroArch [INFO] :: Version: 2.0\n" + b"B" * 300
    rec, ev = mod.update_live_state(st2, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": len(newblob),
        "log_mtime": "2", "log_first_cksum": "f 256", "log_changed": 0,
        "data_offset": 100, "data_len": 100, "data_skipped": 0,
        "data": newblob[100:200], "bytes_received": 100,
    }, "run-v", 1, "2026-12-25T00:00:10Z")
    check("live replaced file detected by head fingerprint",
          rec["action"] == "resync_replaced" and rec["resync"]
          and rec["discarded_bytes"] == 100 and st2["log"]["offset"] == 0, rec)
    rec, ev = mod.update_live_state(st2, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": len(newblob),
        "log_mtime": "2", "log_first_cksum": "f 256", "log_changed": 0,
        "data_offset": 0, "data_len": len(newblob), "data_skipped": 0,
        "data": newblob, "bytes_received": 400,
    }, "run-v", 2, "2026-12-25T00:00:20Z")
    check("live replacement reread from zero",
          st2["log"]["offset"] == len(newblob)
          and any(e["text"].startswith("RetroArch [INFO] :: Version: 2.0") for e in ev))
    # backlog gap: drop leading fragment and never concatenate across skip
    st3 = mod.new_live_state("run-w")
    initblob = b"RetroArch [INFO] :: Version: 1.0\n" + b"x" * 70
    mod.update_live_state(st3, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": len(initblob),
        "log_mtime": "1", "log_first_cksum": "g 256", "log_changed": 1,
        "data_offset": 0, "data_len": len(initblob), "data_skipped": 0,
        "data": initblob,
        "bytes_received": len(initblob),
    }, "run-w", 0, "2026-12-25T00:00:00Z")
    gapdata = b"fragment\nRetroArch [INFO] :: FPS 30\n"
    rec, ev = mod.update_live_state(st3, {
        "procs": [], "log_path": log1, "log_name": "1.log", "log_size": 10000,
        "log_mtime": "2", "log_first_cksum": "g 256", "log_changed": 0,
        "data_offset": 5000, "data_len": len(gapdata), "data_skipped": 4900,
        "data": gapdata, "bytes_received": 200,
    }, "run-w", 1, "2026-12-25T00:00:10Z")
    check("live backlog gap marks resync and drops partial first line",
          rec["action"] == "resync_backlog_skip" and rec["resync"]
          and rec["filtered_events"] == 1
          and ev[0]["text"] == "RetroArch [INFO] :: FPS 30"
          and st3["log"]["offset"] == 5000 + len(gapdata), (rec, ev))

    # live_poll_once: failed SSH preserves prior state and records error
    with tempfile.TemporaryDirectory() as td:
        rd = Path(td) / "run"; (rd / "live").mkdir(parents=True)
        st4 = mod.new_live_state("run-err")
        old_raw = mod.run_plink_raw
        try:
            mod.run_plink_raw = lambda *a, **k: (124, None, "timed out after 12s")
            rec, ev = mod.live_poll_once("192.168.123.108", rd, cur, st4, 0, 10.0,
                                         "2026-12-25T00:00:00Z")
        finally:
            mod.run_plink_raw = old_raw
        check("live SSH failure records error and preserves state",
              not rec["ok"] and "timed out" in rec["error"] and rec["duration_ms"] is not None
              and st4["fail_count"] == 1 and st4["log"] is None
              and (rd / "live" / "live-polls.jsonl").is_file()
              and (rd / "live" / "live-state.json").is_file(), rec)

    # lock: one collection task at a time, stale lock recovery
    with tempfile.TemporaryDirectory() as td:
        old_root = mod.TEST_RUNS_DIR
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        try:
            with mod.collection_lock("unit-a"):
                overlapping = False
                try:
                    with mod.collection_lock("unit-b"):
                        pass
                except RuntimeError:
                    overlapping = True
                check("q10ctl lock blocks overlapping collector", overlapping)
            check("q10ctl lock removed after release",
                  not (mod.TEST_RUNS_DIR / ".q10ctl.lock").exists())
            lock = mod.TEST_RUNS_DIR / ".q10ctl.lock"
            lock.mkdir(parents=True)
            (lock / "owner.json").write_text(json.dumps({"pid": 99999999}), encoding="utf-8")
            with mod.collection_lock("unit-stale"):
                pass
            check("q10ctl stale lock recovered safely",
                  not lock.exists())
        finally:
            mod.TEST_RUNS_DIR = old_root

    # cmd_live end-to-end with mocked connect/plink; archive + events + summary
    with tempfile.TemporaryDirectory() as td:
        old_root = mod.TEST_RUNS_DIR
        old_key = mod.DEFAULT_KEY
        old_connect = mod.connect
        old_raw = mod.run_plink_raw
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        key = Path(td) / "dummy.ppk"; key.write_text("x"); mod.DEFAULT_KEY = key
        live_log = cur["log_dir"] + "/retroarch-20261225-010000-77.log"
        live_data = b"RetroArch [INFO] :: Loading dynamic libretro core from: x\nVMRP: startVmrp enter\n"
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        def fake_plink_live(host, remote_cmd, stdin_bytes=None, timeout=None, stdout_path=None):
            script = stdin_bytes.decode("utf-8")
            m = re.search(r'NONCE="([0-9a-f]+)"', script)
            return 0, make_live_bytes(m.group(1), base_fields(
                live_log, len(live_data), 0, live_data, changed=1), live_data), ""
        mod.run_plink_raw = fake_plink_live
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_live = mod.cmd_live(types.SimpleNamespace(
                    label="live-unit", run_id=None, interval=2.0, duration=0.01, json=True))
        finally:
            mod.TEST_RUNS_DIR = old_root
            mod.DEFAULT_KEY = old_key
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            sys.stdout = old_stdout
        try:
            live_result = json.loads(buf.getvalue())
        except Exception:
            live_result = {}
        check("cmd_live creates live-session archive and summary",
              rc_live == 0 and live_result.get("polls") == 1
              and live_result.get("ok_polls") == 1 and live_result.get("filtered_events") == 2
              and (Path(live_result.get("run_dir", "/nonexistent")) / "live" /
                   "live-events.jsonl").is_file(), (rc_live, live_result, buf.getvalue()[:300]))
        live_run_dir = Path(live_result.get("run_dir", "/nonexistent"))
        live_run_id = live_result.get("run_id")
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"

        # finalize tests use the live run dir in temp; restore via same td still exists
        # (td is alive inside this block)

        # finalize helpers for this temp tree
        def mk_status(raw_bytes, path=live_log, cksum=None, gzip_ok=False, running=False,
                      mtime="100"):
            return {
                "ok": True,
                "logs": {"exists": True, "path": path, "name": os.path.basename(path),
                         "size": len(raw_bytes),
                         "cksum": mod.posix_cksum(raw_bytes) if cksum is None else cksum,
                         "mtime": mtime, "first_cksum": "h 256"},
                "retroarch": {"running": running, "pid": 77 if running else None,
                              "processes": []},
                "device_tools": {"gzip": gzip_ok, "tar": False, "storage_free_kb": 1000},
            }

        # finalize requires explicit user confirmation with no device access
        old_connect = mod.connect
        called = {"connect": 0}
        mod.connect = lambda: (called.__setitem__("connect", called["connect"] + 1) or
                               ({"host": "192.168.123.108"}, True))
        try:
            rc_unconf = mod.cmd_finalize(types.SimpleNamespace(
                run_id=live_run_id, user_confirmed=False, compression="auto",
                stability_wait=0.0, json=True))
        finally:
            mod.connect = old_connect
        check("finalize refuses without --user-confirmed and touches no device",
              rc_unconf == 2 and called["connect"] == 0)

        # helper to run finalize with mocked status/pscp/plink
        def run_finalize_mock(run_id, run_dir, status_seq, raw_for_pscp=None,
                              compression="host", gzip_stream=None, stability_wait=0.0):
            old_connect, old_build = mod.connect, mod.build_status
            old_run, old_sub, old_stdout = mod.subprocess.run, None, sys.stdout
            seq = list(status_seq)
            mod.connect = lambda: ({"host": "192.168.123.108"}, True)
            def fake_build(conn, profile=None):
                return seq.pop(0) if len(seq) > 1 else seq[0]
            mod.build_status = fake_build
            def fake_subproc(cmd, **kwargs):
                if cmd and cmd[0] == mod.PSCP:
                    dest = Path(cmd[-1])
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(raw_for_pscp)
                    return type("P", (), {"returncode": 0, "stdout": "", "stderr": ""})()
                raise AssertionError("unexpected subprocess: %r" % (cmd,))
            old_sub = mod.subprocess.run
            mod.subprocess.run = fake_subproc
            old_plink = mod.run_plink_raw
            if gzip_stream is not None:
                def fake_plink(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
                    if stdout_path:
                        Path(stdout_path).write_bytes(_gzip.compress(gzip_stream, mtime=0))
                        return 0, None, ""
                    return old_plink(host, cmd, stdin_bytes, timeout, stdout_path)
                mod.run_plink_raw = fake_plink
            buf2 = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf2):
                    rc = mod.cmd_finalize(types.SimpleNamespace(
                        run_id=run_id, user_confirmed=True, compression=compression,
                        stability_wait=stability_wait, json=True))
            finally:
                mod.connect, mod.build_status = old_connect, old_build
                mod.subprocess.run = old_sub
                mod.run_plink_raw = old_plink
                sys.stdout = old_stdout
            try:
                res = json.loads(buf2.getvalue())
            except Exception:
                res = {}
            return rc, res

        # host compression path, two stable pre-status checks + post status
        raw_ok = b"RetroArch [INFO] :: Version: 1.3.6.3\nVMRP: initVmrp ok\n"
        st_ok = mk_status(raw_ok)
        rc_fin, res_fin = run_finalize_mock(
            live_run_id, live_run_dir, [st_ok, st_ok, st_ok],
            raw_for_pscp=raw_ok, compression="host")
        final_dir = live_run_dir
        check("finalize host-compression produces complete verified archive",
              rc_fin == 0 and res_fin.get("status") == "complete"
              and res_fin.get("evidence_complete") is True
              and (final_dir / "logs" / "log").read_bytes() == raw_ok
              and _gzip.decompress((final_dir / "logs" / "log.gz").read_bytes()) == raw_ok
              and (final_dir / "final.json").is_file()
              and (final_dir / "SHA256SUMS").is_file()
              and "logs/log" in (final_dir / "SHA256SUMS").read_text(), (rc_fin, res_fin))
        check("finalize records both raw and compressed SHA256 and device checks",
              res_fin["files"]["raw"]["sha256"] == hashlib.sha256(raw_ok).hexdigest()
              and res_fin["files"]["raw"]["cksum"] == mod.posix_cksum(raw_ok)
              and res_fin["files"]["compressed"]["sha256"] ==
              hashlib.sha256((final_dir / "logs" / "log.gz").read_bytes()).hexdigest()
              and res_fin["checks"]["size_match_device"]
              and res_fin["checks"]["cksum_match_device"])
        # second finalize must refuse overwrite
        rc_again, _ = run_finalize_mock(live_run_id, live_run_dir, [st_ok],
                                        raw_for_pscp=raw_ok)
        check("finalize refuses to overwrite existing final archive", rc_again == 1)

        # still-changing log => incomplete, exit 4, no PASS
        with tempfile.TemporaryDirectory() as td2:
            old_root = mod.TEST_RUNS_DIR
            mod.TEST_RUNS_DIR = Path(td2) / "test-runs"
            try:
                rid, rdir, _meta = mod._new_runtime_run("still-changing")
                raw1 = b"line one\n"
                raw2 = b"line one\nline two\n"
                st1s = mk_status(raw1, mtime="1")
                st2s = mk_status(raw2, mtime="2")
                post = mk_status(raw2, mtime="2")
                rc_sc, res_sc = run_finalize_mock(
                    rid, rdir, [st1s, st2s, post], raw_for_pscp=raw2,
                    compression="host")
                check("finalize marks still-changing log incomplete (exit 4)",
                      rc_sc == 4 and res_sc.get("status") == "incomplete"
                      and res_sc.get("evidence_complete") is False
                      and res_sc.get("checks", {}).get("log_stable_between_pre_checks") is False,
                      (rc_sc, res_sc.get("checks")))
            finally:
                mod.TEST_RUNS_DIR = old_root

        # device compression stream path
        with tempfile.TemporaryDirectory() as td2:
            old_root = mod.TEST_RUNS_DIR
            mod.TEST_RUNS_DIR = Path(td2) / "test-runs"
            try:
                rid, rdir, _meta = mod._new_runtime_run("device-gz")
                raw_d = b"VMRP: loadCode ok\n" * 3000
                st_d = mk_status(raw_d, gzip_ok=True)
                rc_d, res_d = run_finalize_mock(
                    rid, rdir, [st_d, st_d, st_d], compression="device",
                    gzip_stream=raw_d)
                check("finalize device-gzip streaming verifies complete archive",
                      rc_d == 0 and res_d.get("status") == "complete"
                      and res_d.get("compression", {}).get("device_streamed_gzip") is True
                      and (rdir / "logs" / "log").read_bytes() == raw_d
                      and _gzip.decompress((rdir / "logs" / "log.gz").read_bytes()) == raw_d,
                      (rc_d, res_d.get("status"), res_d.get("checks")))
            finally:
                mod.TEST_RUNS_DIR = old_root

        # device compression unavailable fails closed before transfer
        with tempfile.TemporaryDirectory() as td2:
            old_root = mod.TEST_RUNS_DIR
            mod.TEST_RUNS_DIR = Path(td2) / "test-runs"
            try:
                rid, rdir, _meta = mod._new_runtime_run("no-gzip")
                raw_d = b"VMRP: loadCode ok\n"
                st_d = mk_status(raw_d, gzip_ok=False)
                rc_ng, _res = run_finalize_mock(
                    rid, rdir, [st_d, st_d], compression="device")
                check("finalize device compression unavailable fails closed",
                      rc_ng == 1 and not (rdir / "final.json").exists())
            finally:
                mod.TEST_RUNS_DIR = old_root

        # checksum mismatch => incomplete / exit 4, evidence archived
        with tempfile.TemporaryDirectory() as td2:
            old_root = mod.TEST_RUNS_DIR
            mod.TEST_RUNS_DIR = Path(td2) / "test-runs"
            try:
                rid, rdir, _meta = mod._new_runtime_run("bad-cksum")
                raw_b = b"RetroArch [INFO] :: Version: 1.3.6.3\n"
                bad_st = mk_status(raw_b, cksum=12345)
                rc_bad, res_bad = run_finalize_mock(
                    rid, rdir, [bad_st, bad_st, bad_st], raw_for_pscp=raw_b,
                    compression="host")
                check("finalize cksum mismatch marks incomplete",
                      rc_bad == 4 and res_bad.get("status") == "incomplete"
                      and res_bad.get("checks", {}).get("cksum_match_device") is False
                      and (rdir / "final.json").is_file(),
                      (rc_bad, res_bad.get("checks")))
            finally:
                mod.TEST_RUNS_DIR = old_root
        # restore the outer original test-runs root before leaving this temp dir
        mod.TEST_RUNS_DIR = old_root


    # ------------------------------------------------------------------
    # Root libscreen screenshot / key injection (offline)
    # ------------------------------------------------------------------
    check("root helper bootstrap uses system Python via setuidgid and restores uid 0",
          "setuidgid apps" in mod.ROOT_PYTHON_REMOTE
          and "/usr/bin/python3.2" in mod.ROOT_PYTHON_REMOTE
          and "os.setuid(0)" in mod.ROOT_PYTHON_REMOTE
          and "/base/bin/on -A allow,setuid,all,inherit" in mod.ROOT_PYTHON_REMOTE
          and "PYTHONHOME=/usr" in mod.ROOT_PYTHON_REMOTE)
    check("screenshot tool metadata is explicit and read-only on device",
          mod.SCREENSHOT_TOOL.get("status") == "available"
          and mod.SCREENSHOT_TOOL.get("device_write") is False
          and "screen_read_display" in mod.SCREENSHOT_TOOL.get("method", ""))
    check("key aliases cover Q10 physical/system and standard keys",
          mod.parse_key_spec("a") == 0x61
          and mod.parse_key_spec("A") == 0x61
          and mod.parse_key_spec("back") == 0xF232
          and mod.parse_key_spec("menu") == 0xF067
          and mod.parse_key_spec("volume-up") == 0xF21D
          and mod.parse_key_spec("volume-down") == 0xF21E
          and mod.parse_key_spec("0xF01B") == 0xF01B
          and mod.parse_key_spec("volume_up") == 0xF21D)
    for bad_spec in ("", "no-such-key", "0xZZ", "-1"):
        rejected = False
        try:
            mod.parse_key_spec(bad_spec)
        except ValueError:
            rejected = True
        check("invalid key spec rejected: %r" % bad_spec, rejected)
    names, syms = mod.parse_key_list(["shift", "a"])
    check("key combo resolves names and symbols",
          names == ["shift", "a"] and syms == [0xF0E1, 0x61])
    key_script_tap = mod.build_key_script([0x61], "tap", 50)
    key_script_down = mod.build_key_script([0xF232], "down", 0)
    key_script_combo = mod.build_key_script([0xF21D, 0xF21E], "tap", 1000)
    check("key helper scripts are valid Python and contain no placeholders",
          compile(key_script_tap, "<key-tap>", "exec")
          and compile(key_script_down, "<key-down>", "exec")
          and compile(key_script_combo, "<key-combo>", "exec")
          and "KEYS = [97]" in key_script_tap
          and 'ACTION = "tap"' in key_script_tap
          and "HOLD_MS = 50" in key_script_tap
          and "KEYS = [61981, 61982]" in key_script_combo
          and "__KEYS__" not in key_script_tap and "__ACTION__" not in key_script_tap
          and "__HOLD_MS__" not in key_script_tap and "__SEQ_START__" not in key_script_tap
          and "screen_inject_event" in key_script_tap
          and "inject_event" in key_script_tap)
    for bad_args in [(([1], "bad", 0)), (([], "tap", 0)), (([1], "tap", -1)),
                     (([1], "tap", mod.KEY_HOLD_MAX_MS + 1))]:
        rejected = False
        try:
            mod.build_key_script(*bad_args)
        except ValueError:
            rejected = True
        check("invalid key helper args rejected: %r" % (bad_args,), rejected)
    shot_script = (mod.SCREENSHOT_SCRIPT
                   .replace("__MAX_DIM__", str(mod.SCREENSHOT_MAX_DIM))
                   .replace("__MAX_PIXELS__", str(mod.SCREENSHOT_MAX_PIXELS))
                   .replace("__MAX_BYTES__", str(mod.SCREENSHOT_MAX_BYTES)))
    check("screenshot helper script is valid Python, raw-streaming and read-only device side",
          compile(shot_script, "<screenshot>", "exec")
          and "screen_read_display" in shot_script
          and "create_context(byref(ctx), 8)" in shot_script
          and "ctypes.string_at" in shot_script
          and "raw_bytes > MAX_BYTES" in shot_script
          and "os.write(1" in shot_script
          and "P6" not in shot_script
          and "for x in range(w)" not in shot_script
          and "screen_inject_event" not in shot_script
          and "screencapture" not in shot_script
          and "screen_photo" not in shot_script.lower()
          and "open(" not in shot_script)

    def run_key_script_fake(script_text, fail_pred):
        """Execute generated device key helper with a fake ctypes/libscreen."""
        import sys as _sys
        import types as _types
        import os as _os
        state = {"next_ev": 0, "props": {}, "calls": 0, "all_calls": []}

        class Ref:
            def __init__(self, obj):
                self.obj = obj

        class FakeArray:
            def __init__(self, cls, n):
                self.items = [cls() for _ in range(n)]
            def __call__(self):
                return self.items
            def __getitem__(self, idx):
                return self.items[idx]
            def __setitem__(self, idx, val):
                self.items[idx] = val

        class FakeMeta(type):
            def __mul__(cls, n):
                return FakeArray(cls, n)

        class FakeValue(metaclass=FakeMeta):
            def __init__(self, value=0):
                self.value = value

        class FakeLib:
            def __getattr__(self, name):
                def fn(*args):
                    if name == "screen_create_context":
                        args[0].obj.value = 123
                        return 0
                    if name == "screen_get_context_property_iv":
                        args[2].obj.value = 1
                        return 0
                    if name == "screen_get_context_property_pv":
                        args[2][0] = 456
                        return 0
                    if name == "screen_create_event":
                        state["next_ev"] += 1
                        ev_id = state["next_ev"]
                        state["props"][ev_id] = {}
                        args[0].obj.value = ev_id
                        return 0
                    if name == "screen_set_event_property_iv":
                        state["props"].setdefault(args[0], {})[args[1]] = args[2].obj.value
                        return 0
                    if name == "screen_inject_event":
                        props = state["props"].get(args[1], {})
                        state["calls"] += 1
                        rec = {"sym": props.get(28),
                               "cap": props.get(24),
                               "flags": props.get(25, 0),
                               "mod": props.get(26),
                               "down": bool(props.get(25, 0) & 1),
                               "call": state["calls"]}
                        state["all_calls"].append(rec)
                        return -1 if fail_pred(rec) else 0
                    if name in ("screen_destroy_event", "screen_destroy_context"):
                        return 0
                    raise AssertionError("unexpected libscreen call: %s" % name)
                return fn

        fake_ctypes = _types.ModuleType("ctypes")
        fake_ctypes.c_int = FakeValue
        fake_ctypes.c_void_p = FakeValue
        fake_ctypes.POINTER = lambda _t: object
        fake_ctypes.byref = Ref
        fake_ctypes.cast = lambda arr, _t: arr
        fake_ctypes.CDLL = lambda _name: FakeLib()
        old_ctypes = _sys.modules.get("ctypes")
        old_stdout = _sys.stdout
        old_geteuid = _os.geteuid
        buf = io.StringIO()
        _sys.modules["ctypes"] = fake_ctypes
        _sys.stdout = buf
        _os.geteuid = lambda: 0
        rc = 0
        try:
            try:
                exec(compile(script_text, "<key-helper>", "exec"),
                     {"__name__": "__main__"})
            except SystemExit as exc:
                rc = exc.code
        finally:
            _sys.stdout = old_stdout
            _os.geteuid = old_geteuid
            if old_ctypes is None:
                _sys.modules.pop("ctypes", None)
            else:
                _sys.modules["ctypes"] = old_ctypes
        lines = [line for line in buf.getvalue().splitlines() if line.strip()]
        meta = json.loads(lines[-1]) if lines else {}
        return rc, meta, state["all_calls"]

    rc_kt, meta_kt, calls_kt = run_key_script_fake(
        mod.build_key_script([97, 98], "tap", 1), lambda _e: False)
    check("key helper fake runtime sends down in order and up in reverse",
          rc_kt == 0 and meta_kt.get("ok") is True
          and [(c["sym"], c["down"]) for c in calls_kt] == [
              (97, True), (98, True), (98, False), (97, False)], (rc_kt, meta_kt, calls_kt))
    check("key helper sets KEY_CAP/KEY_SYM, CAP_VALID|SYM_VALID and modifiers",
          all(c["cap"] == c["sym"] and (c["flags"] & 0xC1) == (0xC0 | int(c["down"]))
              and (c["flags"] & 0x2) == 0 and c["mod"] == 0
              for c in calls_kt), calls_kt)
    rc_kd, meta_kd, calls_kd = run_key_script_fake(
        mod.build_key_script([11, 22], "down", 0),
        lambda e: e["down"] and e["sym"] == 22)
    events_kd = [(e["sym"], e["down"], e["rc"]) for e in meta_kd.get("events", [])]
    check("key explicit down partial failure releases attempted keys in reverse",
          rc_kd == 1 and meta_kd.get("ok") is False
          and events_kd == [(11, True, 0), (22, True, -1),
                            (22, False, 0), (11, False, 0)], (rc_kd, meta_kd, events_kd))
    rc_kdr, meta_kdr, _ = run_key_script_fake(
        mod.build_key_script([11, 22], "down", 0),
        lambda e: (e["down"] and e["sym"] == 22) or
                  ((not e["down"]) and e["sym"] == 11))
    events_kdr = [(e["sym"], e["down"], e["rc"]) for e in meta_kdr.get("events", [])]
    check("key partial failure still attempts all releases when one release fails",
          rc_kdr == 1 and meta_kdr.get("ok") is False
          and events_kdr == [(11, True, 0), (22, True, -1),
                             (22, False, 0), (11, False, -1)], (rc_kdr, meta_kdr, events_kdr))
    rc_ku, meta_ku, calls_ku = run_key_script_fake(
        mod.build_key_script([1, 2, 3], "up", 0),
        lambda e: (not e["down"]) and e["sym"] == 2)
    events_ku = [(e["sym"], e["down"], e["rc"]) for e in meta_ku.get("events", [])]
    check("key explicit up continues releasing remaining keys after an error",
          rc_ku == 1 and meta_ku.get("ok") is False
          and events_ku == [(1, False, 0), (2, False, -1), (3, False, 0)]
          and len(calls_ku) == 3, (rc_ku, meta_ku, events_ku))

    # Raw little-endian BGRA stride parser/convert + PNG encoder.
    import struct as _struct
    import zlib as _zlib
    # BGRA byte order: red=(0,0,255,255), green=(0,255,0,255),
    # blue=(255,0,0,255), white=(255,255,255,255), with padding in stride.
    raw_small = (bytes([0, 0, 255, 255, 0, 255, 0, 255]) + b"\xaa" * 4 +
                 bytes([255, 0, 0, 255, 255, 255, 255, 255]) + b"\x55" * 4)
    rgb_small = bytes([255, 0, 0, 0, 255, 0, 0, 0, 255, 255, 255, 255])
    sw, sh, srgb = 2, 2, mod.bgra_raw_to_rgb(raw_small, 2, 2, 12)
    png_small = mod.encode_png_rgb(sw, sh, srgb)
    check("raw BGRA stride converter swaps R/B, yields RGB and PNG encoder writes PNG signature/IHDR",
          srgb == rgb_small
          and png_small.startswith(b"\x89PNG\r\n\x1a\n")
          and b"IHDR" in png_small and b"IDAT" in png_small
          and _struct.unpack(">II", png_small[16:24]) == (2, 2))
    # Extract IDAT and verify scanline payload round-trips.
    pos = 8
    idat = b""
    while pos + 8 <= len(png_small):
        ln = _struct.unpack(">I", png_small[pos:pos + 4])[0]
        typ = png_small[pos + 4:pos + 8]
        data = png_small[pos + 8:pos + 8 + ln]
        if typ == b"IDAT":
            idat += data
        pos += 12 + ln
    check("PNG payload round-trips raw RGB scanlines",
          _zlib.decompress(idat) == b"\x00" + rgb_small[:6] + b"\x00" + rgb_small[6:])
    for bad_raw, bw, bh, bst in [
            (b"", 2, 2, 12), (b"1234567890", 2, 2, 12), (b"x" * 8, 2, 2, 7),
            (b"x" * 12, 0, 1, 12), (b"x" * 12, 4, 1, 12), (b"x" * 16, 2, 2, 12)]:
        rejected = False
        try:
            mod.bgra_raw_to_rgb(bad_raw, bw, bh, bst)
        except ValueError:
            rejected = True
        check("invalid raw BGRA rejected: %r/%d/%d/%d" % (len(bad_raw), bw, bh, bst), rejected)

    # Mocked screenshot helper and archive.
    fake_raw = bytes([1, 2, 3, 255, 4, 5, 6, 255]) + b"\xaa" * 4
    fake_meta = {"ok": True, "width": 2, "height": 1, "display_index": 0,
                 "display_count": 2, "context_flags": 8, "stride": 12,
                 "format": "RGBA8888", "pixel_order": "BGRA",
                 "raw_bytes": len(fake_raw),
                 "setup_ms": 1.0, "read_ms": 2.0, "copy_ms": 0.5,
                 "write_ms": 3.0, "total_ms": 6.5}
    old_raw = mod.run_plink_raw
    try:
        mod.run_plink_raw = lambda host, cmd, stdin_bytes=None, timeout=None, stdout_path=None: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(fake_meta) + "\n")
        shot = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot parses helper metadata and raw BGRA",
              shot.get("ok") and shot.get("raw") == fake_raw
              and shot.get("device_meta", {}).get("width") == 2
              and shot.get("device_meta", {}).get("pixel_order") == "BGRA")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw[:-1], "Q10CTL_SCREEN_META=" + json.dumps(fake_meta) + "\n")
        shot_trunc = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects raw length mismatch",
              not shot_trunc.get("ok") and "length mismatch" in (shot_trunc.get("reason") or ""))
        bad_fmt_meta = dict(fake_meta, format="BGRA8888")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(bad_fmt_meta) + "\n")
        shot_fmt = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects unexpected pixel format",
              not shot_fmt.get("ok") and "pixel format" in (shot_fmt.get("reason") or ""))
        bad_order_meta = dict(fake_meta, pixel_order="RGBA")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(bad_order_meta) + "\n")
        shot_order = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects unexpected pixel byte order",
              not shot_order.get("ok") and "pixel order" in (shot_order.get("reason") or ""))
        mod.run_plink_raw = lambda *a, **k: (
            1, b"", "Q10CTL_SCREEN_META=" + json.dumps({"ok": False, "error": "denied"}) + "\n")
        shot_bad = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot fails closed on helper error",
              not shot_bad.get("ok") and "denied" in (shot_bad.get("reason") or ""))
    finally:
        mod.run_plink_raw = old_raw
    with tempfile.TemporaryDirectory() as td:
        rd = Path(td) / "run"
        rd.mkdir()
        meta_ok = mod.save_screenshot_artifact(rd, {
            "ok": True, "raw": fake_raw, "device_meta": fake_meta, "duration_ms": 7.5})
        meta_bad = mod.save_screenshot_artifact(rd, {"ok": False, "reason": "denied"})
        check("save_screenshot_artifact writes PNG, raw checksum and stage timings",
              meta_ok.get("status") == "ok" and (rd / "screenshot.png").is_file()
              and meta_ok.get("sha256") == hashlib.sha256((rd / "screenshot.png").read_bytes()).hexdigest()
              and meta_ok.get("width") == 2 and meta_ok.get("height") == 1
              and meta_ok.get("device_write") is False
              and meta_ok.get("source", {}).get("sha256") == hashlib.sha256(fake_raw).hexdigest()
              and meta_ok.get("source", {}).get("stride") == 12
              and meta_ok.get("timings", {}).get("device", {}).get("total_ms") == 6.5
              and meta_ok.get("timings", {}).get("host", {}).get("png_ms") is not None
              and meta_bad.get("status") == "failed" and meta_bad.get("reason") == "denied")

    # cmd_screenshot end-to-end (mocked SSH).
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_connect = mod.connect
        old_raw = mod.run_plink_raw
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(fake_meta) + "\n")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_shot = mod.cmd_screenshot(types.SimpleNamespace(label="unit-shot", json=True))
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            sys.stdout = old_stdout
        try:
            shot_result = json.loads(buf.getvalue())
        except Exception:
            shot_result = {}
        shot_dir = Path(shot_result.get("run_dir", "/nonexistent"))
        check("cmd_screenshot archives screenshot/meta/SHA256SUMS",
              rc_shot == 0 and shot_result.get("ok") is True
              and shot_result.get("screenshot", {}).get("status") == "ok"
              and (shot_dir / "screenshot.png").is_file()
              and (shot_dir / "meta.json").is_file()
              and (shot_dir / "SHA256SUMS").is_file(), (rc_shot, shot_result, buf.getvalue()[:300]))

    # capture now takes a real screenshot by default and returns 3 on failure.
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_full = mod.full_status
        old_pull = mod.pull_log
        old_raw = mod.run_plink_raw
        old_emit = mod.emit
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        status_ok = {"ok": True, "profile": mod.profile_identity(),
                     "logs": {"path": cur["log_dir"] + "/retroarch-20261224-120000-123.log"}}
        mod.full_status = lambda: (status_ok, True, {"host": "192.168.123.108"})
        def fake_pull2(host, run_dir, profile=None, remote_path=None):
            (run_dir / "logs").mkdir(parents=True, exist_ok=True)
            (run_dir / "logs" / "log").write_text("device log\n")
            return {"ok": True, "remote_path": remote_path}
        mod.pull_log = fake_pull2
        mod.emit = lambda result, as_json: print(json.dumps(result))
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(fake_meta) + "\n")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_cap = mod._archive(types.SimpleNamespace(label="unit-cap", json=True),
                                      "capture", True)
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.full_status = old_full
            mod.pull_log = old_pull
            mod.run_plink_raw = old_raw
            mod.emit = old_emit
            sys.stdout = old_stdout
        cap_result = json.loads(buf.getvalue())
        check("capture archives real screenshot by default",
              rc_cap == 0 and cap_result.get("ok") is True
              and cap_result.get("screenshot", {}).get("status") == "ok"
              and (Path(cap_result["run_dir"]) / "screenshot.png").is_file(), (rc_cap, cap_result))
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_full = mod.full_status
        old_pull = mod.pull_log
        old_raw = mod.run_plink_raw
        old_emit = mod.emit
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        mod.full_status = lambda: (status_ok, True, {"host": "192.168.123.108"})
        mod.pull_log = fake_pull2
        mod.emit = lambda result, as_json: print(json.dumps(result))
        mod.run_plink_raw = lambda *a, **k: (
            1, b"", "Q10CTL_SCREEN_META=" + json.dumps({"ok": False, "error": "no perm"}) + "\n")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_cap_fail = mod._archive(types.SimpleNamespace(label="unit-capfail", json=True),
                                           "capture", True)
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.full_status = old_full
            mod.pull_log = old_pull
            mod.run_plink_raw = old_raw
            mod.emit = old_emit
            sys.stdout = old_stdout
        cap_fail = json.loads(buf.getvalue())
        check("capture screenshot failure returns 3 but preserves logs/archive",
              rc_cap_fail == 3 and cap_fail.get("screenshot", {}).get("status") == "failed"
              and cap_fail.get("ok") is False
              and (Path(cap_fail["run_dir"]) / "logs" / "log").is_file(), (rc_cap_fail, cap_fail))

    # key command end-to-end + audit file.
    with tempfile.TemporaryDirectory() as td:
        old_connect = mod.connect
        old_raw = mod.run_plink_raw
        old_audit = mod.INPUT_EVENTS_PATH
        old_stdout = sys.stdout
        mod.INPUT_EVENTS_PATH = Path(td) / "input-events.jsonl"
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        seen_key = {}
        def fake_key_plink(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
            seen_key["remote_cmd"] = cmd
            seen_key["script"] = stdin_bytes.decode("utf-8")
            meta = {"ok": True, "context_flags": 2, "context_name": "input_provider",
                    "display_count": 2, "events": [
                        {"sym": 0x61, "down": True, "rc": 0, "seq": 1000},
                        {"sym": 0x61, "down": False, "rc": 0, "seq": 1001}]}
            return 0, json.dumps(meta) + "\n", ""
        mod.run_plink_raw = fake_key_plink
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_key = mod.cmd_key(types.SimpleNamespace(
                    key="a", combo=None, action="tap", hold_ms=50, label="unit-key", json=True))
        finally:
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            mod.INPUT_EVENTS_PATH = old_audit
            sys.stdout = old_stdout
        key_res = json.loads(buf.getvalue())
        audit_lines = (Path(td) / "input-events.jsonl").read_text().splitlines()
        check("cmd_key uses root bootstrap, injects tap and audits result",
              rc_key == 0 and key_res.get("ok") is True
              and key_res.get("context_flags") == 2 and len(key_res.get("events", [])) == 2
              and seen_key.get("remote_cmd") == mod.ROOT_PYTHON_REMOTE
              and 'KEYS = [97]' in seen_key.get("script", "")
              and 'ACTION = "tap"' in seen_key.get("script", "")
              and len(audit_lines) == 1
              and json.loads(audit_lines[0]).get("label") == "unit-key", (rc_key, key_res, audit_lines))
        # combo parse and down/up actions via mocked helper
        with tempfile.TemporaryDirectory() as td2:
            old_connect = mod.connect
            old_raw = mod.run_plink_raw
            old_audit = mod.INPUT_EVENTS_PATH
            old_stdout = sys.stdout
            mod.INPUT_EVENTS_PATH = Path(td2) / "input-events.jsonl"
            mod.connect = lambda: ({"host": "192.168.123.108"}, True)
            seen_combo = {}
            def fake_combo(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
                seen_combo["script"] = stdin_bytes.decode("utf-8")
                meta = {"ok": True, "context_flags": 2, "context_name": "input_provider",
                        "display_count": 2, "events": [
                            {"sym": 0xF21D, "down": True, "rc": 0, "seq": 1000},
                            {"sym": 0xF21E, "down": True, "rc": 0, "seq": 1001},
                            {"sym": 0xF21E, "down": False, "rc": 0, "seq": 1002},
                            {"sym": 0xF21D, "down": False, "rc": 0, "seq": 1003}]}
                return 0, json.dumps(meta) + "\n", ""
            mod.run_plink_raw = fake_combo
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc_combo = mod.cmd_key(types.SimpleNamespace(
                        key=None, combo="volume-up+volume-down", action="tap",
                        hold_ms=1000, label="unit-combo", json=True))
            finally:
                mod.connect = old_connect
                mod.run_plink_raw = old_raw
                mod.INPUT_EVENTS_PATH = old_audit
                sys.stdout = old_stdout
            combo_res = json.loads(buf.getvalue())
            check("cmd_key supports combo with hold and reverse up events",
                  rc_combo == 0 and combo_res.get("ok") is True
                  and "KEYS = [61981, 61982]" in seen_combo.get("script", "")
                  and "HOLD_MS = 1000" in seen_combo.get("script", "")
                  and len(combo_res.get("events", [])) == 4, (rc_combo, combo_res))
            # audit write failure must fail closed (non-zero) even if injection succeeded
            old_connect = mod.connect
            old_raw = mod.run_plink_raw
            old_append = mod.append_input_event
            old_stdout = sys.stdout
            mod.connect = lambda: ({"host": "192.168.123.108"}, True)
            mod.run_plink_raw = fake_key_plink
            mod.append_input_event = lambda _record: "disk full"
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc_audit = mod.cmd_key(types.SimpleNamespace(
                        key="a", combo=None, action="tap", hold_ms=50,
                        label="unit-audit-fail", json=True))
            finally:
                mod.connect = old_connect
                mod.run_plink_raw = old_raw
                mod.append_input_event = old_append
                sys.stdout = old_stdout
            audit_res = json.loads(buf.getvalue())
            check("cmd_key fails closed when audit write fails",
                  rc_audit == 1 and audit_res.get("ok") is False
                  and audit_res.get("audit_error") == "disk full"
                  and "audit write failed" in (audit_res.get("error") or ""),
                  (rc_audit, audit_res))
            # invalid key rejected before any connection/device call
            called = {"connect": 0}
            old_connect = mod.connect
            mod.connect = lambda: (called.__setitem__("connect", 1) or ({"host": "x"}, True))
            try:
                rc_badkey = mod.cmd_key(types.SimpleNamespace(
                    key="no-such-key", combo=None, action="tap", hold_ms=50,
                    label="bad", json=True))
            finally:
                mod.connect = old_connect
            check("cmd_key invalid key exits 2 without device connect",
                  rc_badkey == 2 and called["connect"] == 0)

    # touch click script/command: single tap down+release with audit.
    touch_script = mod.build_touch_script(580, 695, 80)
    check("build_touch_script sets coordinates, touch/release event types and hold",
          "X = 580" in touch_script and "Y = 695" in touch_script
          and "HOLD_MS = 80" in touch_script
          and "inject(100, X, Y, \"touch\")" in touch_script
          and "inject(102, X, Y, \"release\")" in touch_script
          and "(73, 0)" in touch_script and "(112, 0)" in touch_script
          and "(35, pos)" in touch_script and "(41, pos)" in touch_script
          and "(40, size)" in touch_script and "(42, size)" in touch_script
          and touch_script.index("(47, kind)") < touch_script.index("(35, pos)"))
    bad_click = False
    try:
        mod.build_touch_script(-1, 0, 80)
    except ValueError:
        bad_click = True
    check("build_touch_script rejects out-of-range coordinates", bad_click)
    called = {"connect": 0}
    old_connect = mod.connect
    mod.connect = lambda: (called.__setitem__("connect", 1) or ({"host": "x"}, True))
    try:
        rc_badclick = mod.cmd_click(types.SimpleNamespace(
            x=5000, y=0, hold_ms=80, label="bad-click", json=True))
    finally:
        mod.connect = old_connect
    check("cmd_click invalid coordinates exit 2 without device connect",
          rc_badclick == 2 and called["connect"] == 0, (rc_badclick, called))
    with tempfile.TemporaryDirectory() as td:
        old_connect = mod.connect
        old_raw = mod.run_plink_raw
        old_audit = mod.INPUT_EVENTS_PATH
        old_stdout = sys.stdout
        mod.INPUT_EVENTS_PATH = Path(td) / "input-events.jsonl"
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        seen_click = {}
        def fake_click_plink(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
            seen_click["remote_cmd"] = cmd
            seen_click["script"] = stdin_bytes.decode("utf-8")
            meta = {"ok": True, "context_flags": 2, "context_name": "input_provider",
                    "display_count": 2, "events": [
                        {"type": "touch", "event_type": 100, "x": 580, "y": 695,
                         "rc": 0, "seq": 1000},
                        {"type": "release", "event_type": 102, "x": 580, "y": 695,
                         "rc": 0, "seq": 1001}]}
            return 0, json.dumps(meta) + "\n", ""
        mod.run_plink_raw = fake_click_plink
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_click = mod.cmd_click(types.SimpleNamespace(
                    x=580, y=695, hold_ms=80, label="unit-click", json=True))
        finally:
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            mod.INPUT_EVENTS_PATH = old_audit
            sys.stdout = old_stdout
        click_res = json.loads(buf.getvalue())
        click_audit = (Path(td) / "input-events.jsonl").read_text().splitlines()
        check("cmd_click injects touch/release via root bootstrap and audits result",
              rc_click == 0 and click_res.get("ok") is True
              and click_res.get("kind") == "click-event"
              and click_res.get("x") == 580 and click_res.get("y") == 695
              and len(click_res.get("events", [])) == 2
              and seen_click.get("remote_cmd") == mod.ROOT_PYTHON_REMOTE
              and "X = 580" in seen_click.get("script", "")
              and "Y = 695" in seen_click.get("script", "")
              and len(click_audit) == 1
              and json.loads(click_audit[0]).get("schema") == "q10ctl/click-event/1"
              and json.loads(click_audit[0]).get("label") == "unit-click",
              (rc_click, click_res, seen_click, click_audit))

    # launch request validation/build helpers.
    launch_content = "/accounts/1000/removable/sdcard/ROMS/Mrp/角色扮演/神兽传说.mrp"
    launch_core = cur["core_path"]
    check("launch validates allowed content roots and core basename/path",
          mod.validate_launch_content(launch_content) == launch_content
          and mod.validate_launch_core(None, cur) == cur["core_path"]
          and mod.validate_launch_core("vmrp_libretro_qnx.so", cur) == cur["core_path"]
          and mod.validate_launch_content(
              "/accounts/1000/shared/misc/retroarch/content/game.mrp").endswith("game.mrp"))
    for bad in ("/tmp/game.mrp", "relative/game.mrp",
                "/accounts/1000/removable/sdcard/ROMS/../evil.mrp",
                "/accounts/1000/removable/sdcard/ROMS//evil.mrp",
                "/accounts/1000/removable/sdcard/ROMS/evil\n.mrp",
                "/accounts/1000/removable/sdcard/ROMS/"):
        rejected = False
        try:
            mod.validate_launch_content(bad)
        except ValueError:
            rejected = True
        check("launch rejects invalid content path %r" % bad, rejected)
    for bad_core in ("../evil.so", "/accounts/1000/shared/evil.so",
                     cur["data_dir"] + "/cores/sub/evil.so",
                     cur["data_dir"] + "/cores/evil.txt",
                     cur["data_dir"] + "/cores/.so"):
        rejected = False
        try:
            mod.validate_launch_core(bad_core, cur)
        except ValueError:
            rejected = True
        check("launch rejects invalid core path %r" % bad_core, rejected)
    req_bytes = mod.build_launch_request(
        "/accounts/1000/removable/sdcard/ROMS/game.mrp", launch_core)
    check("launch request format is versioned and deterministic",
          req_bytes == ("version=1\ncore=%s\ncontent="
                        "/accounts/1000/removable/sdcard/ROMS/game.mrp\n" % launch_core).encode("utf-8"))
    # missing Q10_PASSWORD / invalid paths exit 2 before device connection.
    old_pw = os.environ.pop("Q10_PASSWORD", None)
    called = {"connect": 0}
    old_connect = mod.connect
    mod.connect = lambda: (called.__setitem__("connect", 1) or ({"host": "x"}, True))
    try:
        rc_nopw = mod.cmd_launch(types.SimpleNamespace(
            content=launch_content, core=None, label="unit-launch", json=True))
        os.environ["Q10_PASSWORD"] = "unit-secret-launch"
        rc_badcontent = mod.cmd_launch(types.SimpleNamespace(
            content="/tmp/evil.mrp", core=None, label="unit-launch", json=True))
    finally:
        mod.connect = old_connect
        if old_pw is None:
            os.environ.pop("Q10_PASSWORD", None)
        else:
            os.environ["Q10_PASSWORD"] = old_pw
    check("cmd_launch requires Q10_PASSWORD and validates paths before connecting",
          rc_nopw == 2 and rc_badcontent == 2 and called["connect"] == 0,
          (rc_nopw, rc_badcontent, called))

    # cmd_launch end-to-end: write request, launch once via BarDeploy, verify
    # consumed/running, archive metadata without password.
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_full = mod.full_status
        old_plink = mod.run_plink
        old_subproc = mod.subprocess.run
        old_emit = mod.emit
        old_wait = mod.LAUNCH_SETTLE_WAIT
        old_pw = os.environ.get("Q10_PASSWORD")
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        mod.LAUNCH_SETTLE_WAIT = 0
        os.environ["Q10_PASSWORD"] = "unit-secret-launch"
        base_status = {
            "retroarch": {"running": False, "pid": None, "name": None, "processes": []},
            "logs": {"path": cur["log_dir"] + "/old.log", "size": 100},
            "connection": {"success": True, "host": "192.168.123.108"},
        }
        post_status = {
            "retroarch": {"running": True, "pid": 4242,
                          "name": cur["app_id"],
                          "processes": [{"pid": 4242, "name": cur["app_id"]}]},
            "logs": {"path": cur["log_dir"] + "/new.log", "size": 200},
            "connection": {"success": True, "host": "192.168.123.108"},
        }
        calls = {"full": 0, "write": 0, "check": 0, "launch": 0,
                 "scripts": [], "cmds": []}
        def fake_full():
            calls["full"] += 1
            return (base_status if calls["full"] == 1 else post_status,
                    True, {"host": "192.168.123.108"})
        def fake_plink(host, remote_cmd, stdin_data=None, timeout=None):
            calls["scripts"].append(remote_cmd)
            if "Q10CTL_LAUNCH_WRITE_OK" in remote_cmd:
                calls["write"] += 1
                assert stdin_data == mod.build_launch_request(launch_content, launch_core).decode("utf-8")
                return 0, "Q10CTL_LAUNCH_WRITE_OK\n" + stdin_data, ""
            calls["check"] += 1
            return 0, "ABSENT\n", ""
        def fake_subproc(cmd, **kwargs):
            calls["launch"] += 1
            calls["cmds"].append(list(cmd))
            return types.SimpleNamespace(
                returncode=0,
                stdout="Info: Sending request: LAUNCH\nresult::4242\nInfo: done\n",
                stderr="")
        mod.full_status = fake_full
        mod.run_plink = fake_plink
        mod.subprocess.run = fake_subproc
        mod.emit = lambda result, as_json: print(json.dumps(result))
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_launch = mod.cmd_launch(types.SimpleNamespace(
                    content=launch_content, core=None, label="unit-launch", json=True))
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.full_status = old_full
            mod.run_plink = old_plink
            mod.subprocess.run = old_subproc
            mod.emit = old_emit
            mod.LAUNCH_SETTLE_WAIT = old_wait
            if old_pw is None:
                os.environ.pop("Q10_PASSWORD", None)
            else:
                os.environ["Q10_PASSWORD"] = old_pw
            sys.stdout = old_stdout
        launch_res = json.loads(buf.getvalue())
        run_dir = Path(launch_res.get("run_dir", ""))
        meta_text = (run_dir / "meta.json").read_text() if (run_dir / "meta.json").is_file() else ""
        check("cmd_launch writes request, launches once, verifies consumed and archives without secret",
              rc_launch == 0 and launch_res.get("ok") is True
              and launch_res.get("request_consumed") is True
              and calls["write"] == 1 and calls["launch"] == 1 and calls["full"] == 2
              and "q10-launch-request" in calls["scripts"][0]
              and "chmod 0644" in calls["scripts"][0]
              and calls["cmds"] and "-launchApp" in calls["cmds"][0]
              and cur["app_id"] in calls["cmds"][0]
              and (run_dir / "launch-request.txt").is_file()
              and (run_dir / "SHA256SUMS").is_file()
              and "unit-secret-launch" not in json.dumps(launch_res)
              and "unit-secret-launch" not in meta_text
              and "unit-secret-launch" not in "\n".join(calls["scripts"]),
              (rc_launch, launch_res, calls, meta_text[:500]))

    # Running RetroArch rejects launch before writing request or invoking BarDeploy.
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_full = mod.full_status
        old_plink = mod.run_plink
        old_subproc = mod.subprocess.run
        old_emit = mod.emit
        old_pw = os.environ.get("Q10_PASSWORD")
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        os.environ["Q10_PASSWORD"] = "unit-secret"
        mod.full_status = lambda: ({
            "retroarch": {"running": True, "pid": 99, "name": "x", "processes": []},
            "logs": {"path": "x", "size": 1},
            "connection": {"success": True},
        }, True, {"host": "192.168.123.108"})
        called = {"plink": 0, "subproc": 0}
        mod.run_plink = lambda *a, **k: called.__setitem__("plink", called["plink"] + 1) or (0, "", "")
        mod.subprocess.run = lambda *a, **k: called.__setitem__("subproc", called["subproc"] + 1) or types.SimpleNamespace(returncode=0, stdout="", stderr="")
        mod.emit = lambda result, as_json: print(json.dumps(result))
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_running = mod.cmd_launch(types.SimpleNamespace(
                    content=launch_content, core=None, label="unit-running", json=True))
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.full_status = old_full
            mod.run_plink = old_plink
            mod.subprocess.run = old_subproc
            mod.emit = old_emit
            if old_pw is None:
                os.environ.pop("Q10_PASSWORD", None)
            else:
                os.environ["Q10_PASSWORD"] = old_pw
            sys.stdout = old_stdout
        running_res = json.loads(buf.getvalue())
        check("cmd_launch refuses when RetroArch already running (no device write/launch)",
              rc_running == 1 and running_res.get("ok") is False
              and called["plink"] == 0 and called["subproc"] == 0
              and "already running" in (running_res.get("error") or ""),
              (rc_running, running_res, called))

    # BarDeploy failure is not retried, secret is redacted, and request check recorded.
    with tempfile.TemporaryDirectory() as td:
        old_runs = mod.TEST_RUNS_DIR
        old_full = mod.full_status
        old_plink = mod.run_plink
        old_subproc = mod.subprocess.run
        old_emit = mod.emit
        old_wait = mod.LAUNCH_SETTLE_WAIT
        old_pw = os.environ.get("Q10_PASSWORD")
        old_stdout = sys.stdout
        mod.TEST_RUNS_DIR = Path(td) / "test-runs"
        mod.LAUNCH_SETTLE_WAIT = 0
        os.environ["Q10_PASSWORD"] = "unit-secret-leak-check"
        mod.full_status = lambda: ({
            "retroarch": {"running": False, "pid": None, "name": None, "processes": []},
            "logs": {"path": "old", "size": 1},
            "connection": {"success": True},
        }, True, {"host": "192.168.123.108"})
        def fake_plink_fail(host, remote_cmd, stdin_data=None, timeout=None):
            if "Q10CTL_LAUNCH_WRITE_OK" in remote_cmd:
                return 0, "Q10CTL_LAUNCH_WRITE_OK\n" + stdin_data, ""
            return 0, "PRESENT\n", ""
        mod.run_plink = fake_plink_fail
        launches = {"n": 0}
        def fake_subproc_fail(cmd, **kwargs):
            launches["n"] += 1
            return types.SimpleNamespace(
                returncode=1,
                stdout="Info: Launch failed for password unit-secret-leak-check\n",
                stderr="Error: peer not authenticated unit-secret-leak-check\n")
        mod.subprocess.run = fake_subproc_fail
        mod.emit = lambda result, as_json: print(json.dumps(result))
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_fail = mod.cmd_launch(types.SimpleNamespace(
                    content=launch_content, core=None, label="unit-launch-fail", json=True))
        finally:
            mod.TEST_RUNS_DIR = old_runs
            mod.full_status = old_full
            mod.run_plink = old_plink
            mod.subprocess.run = old_subproc
            mod.emit = old_emit
            mod.LAUNCH_SETTLE_WAIT = old_wait
            if old_pw is None:
                os.environ.pop("Q10_PASSWORD", None)
            else:
                os.environ["Q10_PASSWORD"] = old_pw
            sys.stdout = old_stdout
        fail_res = json.loads(buf.getvalue())
        fail_dir = Path(fail_res.get("run_dir", ""))
        fail_meta = (fail_dir / "meta.json").read_text() if (fail_dir / "meta.json").is_file() else ""
        check("cmd_launch BarDeploy failure not retried and password redacted",
              rc_fail == 1 and fail_res.get("ok") is False and launches["n"] == 1
              and fail_res.get("bardeploy", {}).get("ok") is False
              and "unit-secret-leak-check" not in json.dumps(fail_res)
              and "unit-secret-leak-check" not in fail_meta
              and fail_res.get("request_consumed") is False,
              (rc_fail, fail_res, launches))

    print("Q10CTL_TESTS: %d passed, %d failed" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
