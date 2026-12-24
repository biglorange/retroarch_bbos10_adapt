#!/usr/bin/env python3
"""Offline tests for q10ctl profile identity, layout, parameters and boundaries.

No network/device access: SSH/subprocess calls are replaced with local stubs.
"""
import contextlib
import importlib.machinery
import importlib.util
import io
import json
import os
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
    check("script docstring has no device-write claim", "no device writes" in (mod.__doc__ or ""))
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
        check("status screenshot remains blocked", status["checks"]["screenshot"] == "blocked")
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

    print("Q10CTL_TESTS: %d passed, %d failed" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
