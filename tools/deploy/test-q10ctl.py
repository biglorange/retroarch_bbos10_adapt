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
import signal
import subprocess
import sys
import tempfile
import time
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


def run_touch_script_host(script, fail_rule=None):
    """Execute the generated device helper with a fake ctypes/libscreen."""
    adapted = script.replace("if os.geteuid() != 0:", "if False:")
    adapted = adapted.replace('"euid": os.geteuid()', '"euid": 0')
    injected = []
    next_ev = {"id": 1}
    event_props = {}

    class _Meta(type):
        def __mul__(cls, count):
            def make(*vals):
                out = []
                for i in range(count):
                    if i < len(vals):
                        v = vals[i]
                        out.append(v.value if hasattr(v, "value") else int(v))
                    else:
                        out.append(0)
                return out
            return make

    class FakeCInt(metaclass=_Meta):
        def __init__(self, value=0):
            self.value = int(value)

    class FakeCVoid(metaclass=_Meta):
        def __init__(self):
            self.value = 0

    class Byref:
        def __init__(self, obj):
            self.obj = obj

    def byref(obj):
        return Byref(obj)

    def pointer(_cls):
        return _cls

    def cast(obj, _typ):
        return obj

    class FakeFunction:
        def __init__(self, lib, name):
            self.lib = lib
            self.name = name
            self.argtypes = None
            self.restype = None

        def __call__(self, *args):
            name = self.name
            if name == "screen_create_context":
                args[0].obj.value = 1
                return 0
            if name == "screen_destroy_context":
                return 0
            if name == "screen_get_context_property_iv":
                if args[1] == 59:
                    args[2].obj.value = 1
                return 0
            if name == "screen_get_context_property_pv":
                if args[1] == 60:
                    args[2][0] = "display"
                return 0
            if name == "screen_create_event":
                eid = next_ev["id"]
                next_ev["id"] += 1
                args[0].obj.value = eid
                event_props[eid] = {}
                return 0
            if name == "screen_destroy_event":
                return 0
            if name == "screen_set_event_property_iv":
                ev = args[0].value if hasattr(args[0], "value") else args[0]
                arg = args[2]
                if isinstance(arg, Byref):
                    val = arg.obj.value
                elif isinstance(arg, list):
                    val = tuple(arg)
                else:
                    val = arg
                event_props.setdefault(ev, {})[args[1]] = val
                return 0
            if name == "screen_inject_event":
                ev = args[1].value if hasattr(args[1], "value") else args[1]
                props = dict(event_props.get(ev, {}))
                injected.append(props)
                if fail_rule and fail_rule(props):
                    return -1
                return 0
            raise AssertionError("unexpected libscreen call %s" % name)

    class FakeLib:
        def __init__(self):
            self.funcs = {}

        def __getattr__(self, name):
            if name not in self.funcs:
                self.funcs[name] = FakeFunction(self, name)
            return self.funcs[name]

    fake_ctypes = types.ModuleType("ctypes")
    fake_ctypes.c_int = FakeCInt
    fake_ctypes.c_void_p = FakeCVoid
    fake_ctypes.POINTER = pointer
    fake_ctypes.byref = byref
    fake_ctypes.CDLL = lambda name: FakeLib()
    fake_ctypes.cast = cast
    old_ctypes = sys.modules.get("ctypes")
    sys.modules["ctypes"] = fake_ctypes
    buf = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(buf):
            try:
                exec(compile(adapted, "<touch-helper>", "exec"),
                     {"__name__": "__main__"})
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
    finally:
        if old_ctypes is None:
            sys.modules.pop("ctypes", None)
        else:
            sys.modules["ctypes"] = old_ctypes
    lines = [line for line in buf.getvalue().splitlines() if line.strip()]
    meta = json.loads(lines[-1]) if lines else None
    return code, meta, injected


def run_keep_awake_script_fake(script, cleanup_mode="ok", cleanup_query_fails=False,
                               destroy_window_rc=0, destroy_context_rc=0,
                               cleanup_destroy_context_rc=0):
    """Execute the keep-awake helper against a fake libscreen/time/signal."""
    state = {
        "now": 0.0,
        "destroy_context_calls": 0,
        "keep_awakes": 0,
        "ctx_count": 0,
        "ctx": None,
        "props": {},
        "active": False,
        "posted": False,
        "window_created": False,
        "window_destroyed": False,
        "contexts_destroyed": 0,
        "events": [],
        "memset": [],
    }

    class _Meta(type):
        def __mul__(cls, count):
            def make(*vals):
                out = []
                for i in range(count):
                    if i < len(vals):
                        v = vals[i]
                        out.append(v.value if hasattr(v, "value") else int(v))
                    else:
                        out.append(0)
                return out
            return make

    class FakeCInt(metaclass=_Meta):
        def __init__(self, value=0):
            self.value = int(value)

    class FakeCVoid(metaclass=_Meta):
        def __init__(self):
            self.value = 0

    class Byref:
        def __init__(self, obj):
            self.obj = obj

    def byref(obj):
        return Byref(obj)

    def pointer(_cls):
        return _cls

    def cast(obj, _typ):
        return obj

    class FakeFunction:
        def __init__(self, lib, name):
            self.lib = lib
            self.name = name
            self.argtypes = None
            self.restype = None

        def __call__(self, *args):
            name = self.name
            if name == "screen_create_context":
                state["ctx_count"] += 1
                args[0].obj.value = 100 + state["ctx_count"]
                state["events"].append(("create_context", state["ctx_count"]))
                return 0
            if name == "screen_destroy_context":
                state["destroy_context_calls"] += 1
                call_no = state["destroy_context_calls"]
                rc_destroy = 0
                if call_no == 1:
                    rc_destroy = destroy_context_rc
                else:
                    rc_destroy = cleanup_destroy_context_rc
                state["events"].append(("destroy_context", call_no, rc_destroy))
                if rc_destroy != 0:
                    return rc_destroy
                state["contexts_destroyed"] += 1
                return 0
            if name == "screen_get_context_property_iv":
                state["ctx_id"] = args[0].value
                if args[1] == 59:
                    args[2].obj.value = 1
                return 0
            if name == "screen_get_context_property_pv":
                if args[1] == 60:
                    args[2][0] = ("display", state.get("ctx_id"))
                return 0
            if name == "screen_get_display_property_iv":
                token = args[0]
                ctx_id = token[1] if isinstance(token, tuple) else None
                if cleanup_query_fails and state["ctx_count"] >= 2 \
                        and ctx_id == 100 + state["ctx_count"]:
                    return -1
                args[2].obj.value = state["keep_awakes"]
                return 0
            if name == "screen_create_window":
                state["window_created"] = True
                args[0].obj.value = 200 + state["ctx_count"]
                state["events"].append(("create_window",))
                return 0
            if name == "screen_destroy_window":
                if destroy_window_rc != 0:
                    state["events"].append(("destroy_window", destroy_window_rc))
                    return destroy_window_rc
                state["window_destroyed"] = True
                state["active"] = False
                state["events"].append(("destroy_window",))
                if cleanup_mode == "ok":
                    state["keep_awakes"] = 0
                elif cleanup_mode == "wrong":
                    state["keep_awakes"] = 2
                return 0
            if name == "screen_set_window_property_iv":
                prop = args[1]
                vals = list(args[2]) if isinstance(args[2], (list, tuple)) else [args[2]]
                state["props"][prop] = vals
                state["events"].append(("set", prop, vals))
                return 0
            if name == "screen_create_window_buffers":
                state["events"].append(("create_buffers", args[1]))
                return 0
            if name == "screen_get_window_property_pv":
                args[2][0] = "buf0"
                return 0
            if name == "screen_get_buffer_property_pv":
                args[2].obj.value = 4096
                return 0
            if name == "screen_get_buffer_property_iv":
                args[2].obj.value = 64
                return 0
            if name == "screen_post_window":
                state["posted"] = True
                state["events"].append(("post",))
                # Real screen_post_window resets ZORDER and VISIBLE.
                state["props"][54] = [0]
                state["props"][51] = [0]
                return 0
            if name == "screen_flush_context":
                state["events"].append(("flush", args[1]))
                p = state["props"]
                if (state["window_created"] and state["posted"]
                        and not state["window_destroyed"]
                        and p.get(80) == [1] and p.get(54) == [100000]
                        and p.get(51) == [1] and p.get(46) == [3]
                        and p.get(57) == [2] and p.get(16) == [255]):
                    state["active"] = True
                    state["keep_awakes"] = 1
                return 0
            raise AssertionError("unexpected libscreen call %s" % name)

    class FakeLib:
        def __init__(self):
            self.funcs = {}

        def __getattr__(self, name):
            if name not in self.funcs:
                self.funcs[name] = FakeFunction(self, name)
            return self.funcs[name]

    fake_ctypes = types.ModuleType("ctypes")
    fake_ctypes.c_int = FakeCInt
    fake_ctypes.c_void_p = FakeCVoid
    fake_ctypes.POINTER = pointer
    fake_ctypes.byref = byref
    fake_ctypes.CDLL = lambda name: FakeLib()
    fake_ctypes.cast = cast
    def fake_memset(addr, val, size):
        state["memset"].append((addr, val, size))
    fake_ctypes.memset = fake_memset

    fake_time = types.ModuleType("time")
    fake_time.time = lambda: state["now"]
    def fake_sleep(dt):
        state["now"] += float(dt)
    fake_time.sleep = fake_sleep

    fake_signal = types.ModuleType("signal")
    fake_signal.SIGTERM = 15
    fake_signal.SIGINT = 2
    fake_signal.signal = lambda *a: None

    old_ctypes = sys.modules.get("ctypes")
    old_time = sys.modules.get("time")
    old_signal = sys.modules.get("signal")
    sys.modules["ctypes"] = fake_ctypes
    sys.modules["time"] = fake_time
    sys.modules["signal"] = fake_signal
    buf = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(buf):
            try:
                exec(compile(script, "<keep-awake-helper>", "exec"),
                     {"__name__": "__main__"})
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
    finally:
        if old_ctypes is None:
            sys.modules.pop("ctypes", None)
        else:
            sys.modules["ctypes"] = old_ctypes
        if old_time is None:
            sys.modules.pop("time", None)
        else:
            sys.modules["time"] = old_time
        if old_signal is None:
            sys.modules.pop("signal", None)
        else:
            sys.modules["signal"] = old_signal
    ready = done = None
    for line in buf.getvalue().splitlines():
        line = line.strip()
        if line.startswith("Q10CTL_KEEP_AWAKE_READY="):
            ready = json.loads(line.split("=", 1)[1])
        elif line.startswith("Q10CTL_KEEP_AWAKE_DONE="):
            done = json.loads(line.split("=", 1)[1])
    return code, ready, done, state


def run_keep_awake_query_script_fake(script, keep_awakes=0, create_rc=0,
                                     destroy_rc=0, prop_rc=0):
    """Execute the read-only KEEP_AWAKES query helper with fake libscreen."""
    state = {"destroyed": 0, "props": []}

    class _Meta(type):
        def __mul__(cls, count):
            def make(*vals):
                out = []
                for i in range(count):
                    v = vals[i] if i < len(vals) else 0
                    out.append(v.value if hasattr(v, "value") else int(v))
                return out
            return make

    class FakeCInt(metaclass=_Meta):
        def __init__(self, value=0):
            self.value = int(value)

    class FakeCVoid(metaclass=_Meta):
        def __init__(self):
            self.value = 0

    class Byref:
        def __init__(self, obj):
            self.obj = obj

    class FakeFunction:
        def __init__(self, name):
            self.name = name

        def __call__(self, *args):
            name = self.name
            if name == "screen_create_context":
                if create_rc != 0:
                    return create_rc
                args[0].obj.value = 55
                return 0
            if name == "screen_destroy_context":
                state["destroyed"] += 1
                return destroy_rc
            if name == "screen_get_context_property_iv":
                if args[1] == 59:
                    args[2].obj.value = 1
                return 0
            if name == "screen_get_context_property_pv":
                if args[1] == 60:
                    args[2][0] = "disp"
                return 0
            if name == "screen_get_display_property_iv":
                state["props"].append(args[1])
                if prop_rc != 0:
                    return prop_rc
                args[2].obj.value = keep_awakes
                return 0
            raise AssertionError("unexpected libscreen call %s" % name)

    class FakeLib:
        def __getattr__(self, name):
            return FakeFunction(name)

    fake_ctypes = types.ModuleType("ctypes")
    fake_ctypes.c_int = FakeCInt
    fake_ctypes.c_void_p = FakeCVoid
    fake_ctypes.POINTER = lambda _x: _x
    fake_ctypes.byref = lambda obj: Byref(obj)
    fake_ctypes.cast = lambda obj, _typ: obj
    fake_ctypes.CDLL = lambda _name: FakeLib()
    old_ctypes = sys.modules.get("ctypes")
    sys.modules["ctypes"] = fake_ctypes
    buf = io.StringIO()
    code = 0
    try:
        with contextlib.redirect_stdout(buf):
            try:
                exec(compile(script, "<keep-awake-query>", "exec"),
                     {"__name__": "__main__"})
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
    finally:
        if old_ctypes is None:
            sys.modules.pop("ctypes", None)
        else:
            sys.modules["ctypes"] = old_ctypes
    meta = None
    for line in buf.getvalue().splitlines():
        if line.startswith("Q10CTL_KEEP_AWAKE_QUERY="):
            meta = json.loads(line.split("=", 1)[1])
    return code, meta, state


FAKE_Q10_PLINK_SCRIPT = r'''#!/usr/bin/env python3
import json, os, re, signal, sys, time

args = sys.argv[1:]
last = args[-1] if args else ""
env = os.environ


def log(msg):
    path = env.get("Q10CTL_FAKE_PLINK_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(msg + "\n")


if "Q10CTL_PROBE_OK" in last:
    print("Q10CTL_PROBE_OK")
    print("UNIT-HOST")
    sys.exit(0)
stdin_text = ""
try:
    stdin_text = sys.stdin.buffer.read().decode("utf-8", "replace")
except Exception:
    stdin_text = ""
log("CALL remote=%r stdin_len=%d" % (last[:40], len(stdin_text)))

if "DURATION_S = " in stdin_text and "Q10CTL_KEEP_AWAKE_READY=" in stdin_text:
    pid = os.getpid()
    pidfile = env.get("Q10CTL_FAKE_HELPER_PIDFILE")
    if pidfile:
        with open(pidfile, "w", encoding="utf-8") as fh:
            fh.write(str(pid))
    ready = {
        "ok": True, "pid": pid, "ppid": os.getppid(), "duration_s": 60,
        "keep_awakes_before": 0, "keep_awakes_after": 1,
        "context_created": True, "window_created": True,
        "context_rc": 0, "window_rc": 0,
    }
    print("Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready, sort_keys=True), flush=True)
    if env.get("Q10CTL_FAKE_HELPER_EXIT") == "1":
        sys.exit(0)
    stop = {"flag": False}
    def on_term(signum, frame):
        stop["flag"] = True
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGINT, on_term)
    while not stop["flag"]:
        try:
            sys.stdout.write("\n")
            sys.stdout.flush()
        except Exception:
            break
        time.sleep(0.05)
    done = {
        "ok": True, "pid": pid, "ppid": os.getppid(), "duration_s": 60,
        "keep_awakes_before": 0, "keep_awakes_after": 1,
        "window_created": True, "context_created": True,
        "window_destroyed": True, "context_destroyed": True,
        "cleanup_baseline_confirmed": True, "keep_awakes_after_cleanup": 0,
        "stop_reason": "signal",
    }
    if env.get("Q10CTL_FAKE_CLEANUP_BAD") == "1":
        done.update({
            "ok": False, "cleanup_baseline_confirmed": False,
            "keep_awakes_after_cleanup": 1,
            "error": "keep_awakes did not return to baseline (1 != 0)",
        })
    print("Q10CTL_KEEP_AWAKE_DONE=" + json.dumps(done, sort_keys=True), flush=True)
    sys.exit(0 if done["ok"] else 1)

m = re.search(r"kill -TERM (\d+)", stdin_text)
if m:
    try:
        os.kill(int(m.group(1)), signal.SIGTERM)
        print("Q10CTL_TERM_RC=0")
    except Exception:
        print("Q10CTL_TERM_RC=1")
    sys.exit(0)

if "Q10CTL_KEEP_AWAKE_QUERY=" in stdin_text:
    ka = 1 if env.get("Q10CTL_FAKE_QUERY_STALE") == "1" else 0
    obj = {"ok": True, "keep_awakes": ka, "context_created": True,
           "context_destroyed": True, "context_rc": 0, "context_destroy_rc": 0}
    print("Q10CTL_KEEP_AWAKE_QUERY=" + json.dumps(obj, sort_keys=True))
    sys.exit(0)

if "Q10CTL_HELPER_PRESENT" in stdin_text:
    present = "1" if env.get("Q10CTL_FAKE_HELPER_PRESENT") == "1" else "0"
    print("Q10CTL_HELPER_PRESENT=" + present)
    sys.exit(0)

if "Q10CTL_DEVSTATE_BEGIN" in stdin_text:
    print("Q10CTL_DEVSTATE_BEGIN")
    print("DEVICE_UTC=2026-12-26T14:00:00Z")
    print("NAV_LOCKED=notLocked")
    print("NAV_PAGE=Main")
    print("NAV_IDLE=idle")
    print("MEM_TOTAL_KB=2097152")
    print("MEM_FREE_KB=1000000")
    print("Q10CTL_DEVSTATE_END")
    sys.exit(0)

if "Q10CTL_BEGIN" in stdin_text:
    print("Q10CTL_BEGIN")
    print("HOSTNAME=UNIT-HOST")
    print("CORE_EXISTS=0")
    print("CFG_EXISTS=0")
    print("LOG_DIR_EXISTS=0")
    print("TOOL_GZIP=0")
    print("TOOL_TAR=1")
    print("Q10CTL_END")
    sys.exit(0)

if "Q10CTL_LIVE_BEGIN" in stdin_text:
    m = re.search(r'NONCE="([0-9a-f]+)"', stdin_text)
    nonce = m.group(1) if m else "deadbeef"
    data = b"RetroArch [INFO] :: [nano_j2me] prof t=2000ms phase=RUN dt=2000ms insns 500.0M/s\n"
    lines = [
        "Q10CTL_LIVE_BEGIN", "HOSTNAME=UNIT-HOST", "LOG_PATH=", "LOG_NAME=",
        "LOG_SIZE=0", "LOG_MTIME=", "LOG_FIRST_CKSUM=", "LOG_CHANGED=0",
        "DATA_OFFSET=0", "DATA_LEN=%d" % len(data), "DATA_SKIPPED=0",
        "NAV_LOCKED=notLocked", "NAV_PAGE=Main", "NAV_IDLE=idle",
        "MEM_TOTAL_KB=2097152", "MEM_FREE_KB=1000000",
        "RA_PID=1234", "RA_CPU=1.500|0.250",
        "RA_map_size=0x100", "RA_map_phys=0x80", "RA_rss_wired=0x20",
        "TOOL_GZIP=0", "TOOL_TAR=1", "RA_PROC=1234 RetroArch",
    ]
    out = ("\n".join(lines) + "\nQ10CTL_DATA_BEGIN_%s\n" % nonce).encode() + data
    out += ("\nQ10CTL_DATA_END_%s\nQ10CTL_LIVE_END\n" % nonce).encode()
    sys.stdout.buffer.write(out)
    sys.stdout.buffer.flush()
    sys.exit(0)
sys.exit(0)
'''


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
          and mod.parse_key_spec("tab") == 0xF009
          and mod.parse_key_spec("escape") == 0xF01B
          and mod.parse_key_spec("minus") == 0x2D
          and mod.parse_key_spec("equals") == 0x3D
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
        bad_fmt_meta = dict(fake_meta, format="RGB565")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(bad_fmt_meta) + "\n")
        shot_fmt = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects unsupported pixel format",
              not shot_fmt.get("ok") and "pixel format" in (shot_fmt.get("reason") or ""))
        bad_order_meta = dict(fake_meta, pixel_order="RGB")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(bad_order_meta) + "\n")
        shot_order = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects unsupported pixel byte order",
              not shot_order.get("ok") and "pixel order" in (shot_order.get("reason") or ""))
        rgba_order_meta = dict(fake_meta, pixel_order="RGBA")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(rgba_order_meta) + "\n")
        shot_rgba = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot accepts metadata-driven RGBA order",
              shot_rgba.get("ok") is True)
        missing_meta = dict(fake_meta)
        missing_meta.pop("stride")
        mod.run_plink_raw = lambda *a, **k: (
            0, fake_raw, "Q10CTL_SCREEN_META=" + json.dumps(missing_meta) + "\n")
        shot_missing = mod.capture_root_screenshot("192.168.123.108")
        check("capture_root_screenshot rejects incomplete metadata",
              not shot_missing.get("ok") and "metadata" in (shot_missing.get("reason") or ""))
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
              and meta_ok.get("agent_image", {}).get("file") == "screenshot.optimized.webp"
              and meta_ok.get("agent_image", {}).get("status") == "optimized"
              and meta_ok.get("agent_image", {}).get("recommended_tool") == "read"
              and meta_ok.get("optimization", {}).get("status") == "ok"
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
        shot_sum = (shot_dir / "SHA256SUMS").read_text(encoding="utf-8") if (shot_dir / "SHA256SUMS").is_file() else ""
        shot_meta = json.loads((shot_dir / "meta.json").read_text(encoding="utf-8")) if (shot_dir / "meta.json").is_file() else {}
        check("cmd_screenshot archives screenshot/meta/SHA256SUMS",
              rc_shot == 0 and shot_result.get("ok") is True
              and shot_result.get("screenshot", {}).get("status") == "ok"
              and (shot_dir / "screenshot.png").is_file()
              and (shot_dir / "meta.json").is_file()
              and (shot_dir / "SHA256SUMS").is_file()
              and shot_result.get("agent_image", {}).get("file") == "screenshot.optimized.webp"
              and (shot_dir / shot_result.get("agent_image", {}).get("file", "missing")).is_file()
              and "screenshot.png" in shot_sum and "screenshot.optimized.webp" in shot_sum
              and shot_meta.get("agent_image", {}).get("path", "").endswith("screenshot.optimized.webp"),
              (rc_shot, shot_result, buf.getvalue()[:300]))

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
              and (Path(cap_result["run_dir"]) / "screenshot.png").is_file()
              and cap_result.get("agent_image", {}).get("file", "").startswith("screenshot.optimized.")
              and (Path(cap_result["run_dir"]) / cap_result["agent_image"]["file"]).is_file(),
              (rc_cap, cap_result))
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

    # ------------------------------------------------------------------
    # Host screenshot post-processing + provider/model-independent Agent image
    # ------------------------------------------------------------------
    def _raw_rows(rows, pixel_order, padding):
        height = len(rows)
        width = len(rows[0])
        rowbytes = width * 4
        stride = rowbytes + padding
        out = bytearray()
        for row in rows:
            for r, g, b in row:
                px = bytearray(4)
                px[pixel_order.index("R")] = r
                px[pixel_order.index("G")] = g
                px[pixel_order.index("B")] = b
                px[pixel_order.index("A") if "A" in pixel_order else pixel_order.index("X")] = 0xFF
                out.extend(px)
            out.extend(b"\xde" * padding)
        return bytes(out), stride, rowbytes

    _meta_rows = [
        [(255, 0, 0), (0, 255, 0), (0, 0, 255), (17, 18, 19)],
        [(1, 2, 3), (4, 5, 6), (7, 8, 9), (250, 251, 252)],
        [(200, 10, 20), (30, 40, 50), (60, 70, 80), (90, 100, 110)],
    ]
    _meta_expected = bytes(v for row in _meta_rows for px in row for v in px)
    for _order in ("RGBA", "BGRA", "ARGB", "ABGR", "RGBX", "BGRX", "XRGB", "XBGR"):
        for _pad in (0, 5, 11):
            _raw, _stride, _rowbytes = _raw_rows(_meta_rows, _order, _pad)
            _meta = {
                "width": 4, "height": 3, "stride": _stride,
                "format": "RGBA8888", "pixel_order": _order,
                "raw_bytes": len(_raw),
            }
            _converted = mod.raw_screenshot_to_rgb(_raw, _meta)
            check("metadata-driven %s raw conversion preserves all pixels (padding=%d)" % (
                      _order, _pad),
                  _converted == _meta_expected
                  and mod.validate_screenshot_metadata(_meta, _raw)["row_padding_bytes"] == _pad)

    _valid_meta = {"width": 4, "height": 2, "stride": 17,
                   "format": "BGRA8888", "pixel_order": "RGBA",
                   "raw_bytes": 34, "raw_sha256": hashlib.sha256(b"\x00" * 34).hexdigest()}
    _valid_meta_no_sha = {k: v for k, v in _valid_meta.items() if k != "raw_sha256"}
    check("metadata validation accepts non-default dimensions/stride/order/checksum",
          mod.validate_screenshot_metadata(_valid_meta, b"\x00" * 34)["stride"] == 17
          and mod.validate_screenshot_metadata(_valid_meta_no_sha, b"\x00" * 34)["format"] == "BGRA8888")
    _bad_meta_cases = [
        ("missing-width", {k: v for k, v in _valid_meta_no_sha.items() if k != "width"}),
        ("bool-width", dict(_valid_meta_no_sha, width=True)),
        ("zero-height", dict(_valid_meta_no_sha, height=0)),
        ("unknown-format", dict(_valid_meta_no_sha, format="RGB565")),
        ("missing-order", {k: v for k, v in _valid_meta_no_sha.items() if k != "pixel_order"}),
        ("bad-order", dict(_valid_meta_no_sha, pixel_order="RGB")),
        ("short-stride", dict(_valid_meta_no_sha, stride=15, raw_bytes=30)),
        ("raw-bytes-mismatch", dict(_valid_meta_no_sha, raw_bytes=33)),
        ("bad-checksum", dict(_valid_meta, raw_sha256="0" * 64)),
        ("oversize-dim", dict(_valid_meta_no_sha, width=4097, stride=16388, raw_bytes=32776)),
    ]
    for _name, _bad_meta in _bad_meta_cases:
        _rejected = False
        try:
            mod.validate_screenshot_metadata(_bad_meta, b"\x00" * 34)
        except ValueError:
            _rejected = True
        check("metadata validation rejects %s" % _name, _rejected)
    for _case, _payload in (("truncated", b"\x00" * 33), ("extra", b"\x00" * 35),
                            ("nonbytes", "x" * 34)):
        _rejected = False
        try:
            mod.validate_screenshot_metadata(_valid_meta_no_sha, _payload)
        except ValueError:
            _rejected = True
        check("metadata validation rejects %s payload" % _case, _rejected)

    _host_rows = [[(255, 0, 0), (0, 255, 0), (0, 0, 255)],
                  [(1, 2, 3), (4, 5, 6), (7, 8, 9)]]
    _host_expected = bytes(v for row in _host_rows for px in row for v in px)
    _host_raw, _host_stride, _host_rowbytes = _raw_rows(_host_rows, "RGBA", 6)
    _host_meta = {"width": 3, "height": 2, "stride": _host_stride,
                  "format": "RGBA8888", "pixel_order": "RGBA",
                  "raw_bytes": len(_host_raw), "setup_ms": 1.0,
                  "read_ms": 2.0, "copy_ms": 0.5, "write_ms": 3.0,
                  "total_ms": 6.5}
    with tempfile.TemporaryDirectory() as td:
        _rd = Path(td) / "run"
        _rd.mkdir()
        _host_shot = {"ok": True, "raw": _host_raw, "device_meta": _host_meta,
                      "duration_ms": 8.5}
        _host_meta_result = mod.save_screenshot_artifact(
            _rd, _host_shot, mod.resolve_image_optimization_options(environ={}))
        _png_bytes = (_rd / "screenshot.png").read_bytes() if (_rd / "screenshot.png").is_file() else b""
        check("Host RGBA+padding processing writes lossless full-resolution PNG",
              _host_meta_result.get("status") == "ok"
              and _host_meta_result.get("width") == 3
              and _host_meta_result.get("height") == 2
              and _host_meta_result.get("source", {}).get("byte_order") == "RGBA"
              and _host_meta_result.get("source", {}).get("row_padding_bytes") == 6
              and _host_meta_result.get("source", {}).get("bytes_per_pixel") == 4
              and hashlib.sha256(_png_bytes).hexdigest() == _host_meta_result.get("sha256"),
              _host_meta_result)
        _decode_ok = False
        try:
            from PIL import Image as _PILImage
            _decoded = _PILImage.open(io.BytesIO(_png_bytes))
            _decoded.load()
            _decode_ok = (_decoded.size == (3, 2)
                          and _decoded.convert("RGB").tobytes() == _host_expected)
        except Exception:
            _decode_ok = False
        check("Host PNG preserves colors/orientation/edge pixels without stride padding",
              _decode_ok)
        _before_files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in _rd.iterdir() if p.is_file()}
        _repeat = mod.save_screenshot_artifact(
            _rd, _host_shot, mod.resolve_image_optimization_options(environ={}))
        _after_files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in _rd.iterdir() if p.is_file()}
        check("repeated save_screenshot_artifact fails closed and never overwrites originals",
              _repeat.get("status") == "failed"
              and _before_files == _after_files)

    with tempfile.TemporaryDirectory() as td:
        _rd = Path(td) / "badmeta"
        _rd.mkdir()
        _bad_shot_meta = mod.save_screenshot_artifact(
            _rd, {"ok": True, "raw": _host_raw,
                  "device_meta": dict(_host_meta, format="RGB565"),
                  "duration_ms": 1.0})
        check("invalid metadata fails clearly without writing an image",
              _bad_shot_meta.get("status") == "failed"
              and "pixel format" in (_bad_shot_meta.get("reason") or "")
              and not (_rd / "screenshot.png").exists()
              and not list(_rd.glob("screenshot.optimized.*")))

    with tempfile.TemporaryDirectory() as td:
        _rd = Path(td) / "encodefail"
        _rd.mkdir()
        _old_encode_png = mod.encode_png_rgb
        try:
            mod.encode_png_rgb = lambda *_a, **_k: (_ for _ in ()).throw(
                RuntimeError("PNG encoder boom"))
            _enc_fail = mod.save_screenshot_artifact(
                _rd, _host_shot, mod.resolve_image_optimization_options(environ={}))
        finally:
            mod.encode_png_rgb = _old_encode_png
        check("Host PNG encoding failure returns failed and leaves no partial image",
              _enc_fail.get("status") == "failed"
              and "PNG encoder boom" in (_enc_fail.get("reason") or "")
              and not (_rd / "screenshot.png").exists()
              and not list(_rd.glob("*.tmp")))

    try:
        from PIL import Image as _PILImage
        from PIL import ImageDraw as _PILDraw
        from PIL import ImageFont as _PILFont
        _pil_available = True
    except Exception:
        _PILImage = _PILDraw = _PILFont = None
        _pil_available = False
    check("Pillow available for Agent image optimization tests", _pil_available)

    if _pil_available:
        _fixture = _PILImage.new("RGB", (160, 96), "white")
        _draw = _PILDraw.Draw(_fixture)
        _draw.rectangle([0, 0, 159, 95], outline=(0, 0, 0), width=1)
        _font = _PILFont.load_default()
        _draw.text((8, 8), "q10ctl terminal 2026", fill=(0, 0, 0), font=_font)
        _draw.text((8, 24), "STATUS: OK code=42", fill=(0, 0, 255), font=_font)
        _draw.text((8, 40), "tiny UI: [OK] x", fill=(0, 128, 0), font=_font)
        _draw.rectangle([118, 58, 154, 90], fill=(200, 0, 0))
        _draw.rectangle([128, 68, 140, 80], fill=(255, 255, 255))
        _draw.rectangle([8, 72, 100, 90], outline=(0, 0, 0), width=1)
        _fixture_rgb = _fixture.tobytes()
        _fixture_png = mod.encode_png_rgb(160, 96, _fixture_rgb)

        def _new_fixture_dir(base, name):
            d = base / name
            d.mkdir()
            (d / "screenshot.png").write_bytes(_fixture_png)
            return d

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            _src = _new_fixture_dir(base, "default")
            _orig_sha = hashlib.sha256((_src / "screenshot.png").read_bytes()).hexdigest()
            _opt = mod.optimize_screenshot_image(
                _src, options=mod.resolve_image_optimization_options(environ={}))
            _out = _opt.get("output") or {}
            _opt_path = _src / _out.get("file", "missing")
            _opt_decoded = None
            if _opt_path.is_file():
                _opt_decoded = _PILImage.open(_opt_path)
                _opt_decoded.load()
            check("default optimization creates independent lossless WebP copy",
                  _opt.get("status") == "ok" and _opt.get("fallback") is False
                  and _out.get("file") == "screenshot.optimized.webp"
                  and _out.get("format") == "webp" and _out.get("mode") == "lossless"
                  and _out.get("lossless") is True
                  and _out.get("width") == 160 and _out.get("height") == 96
                  and _out.get("bytes", 0) > 0
                  and hashlib.sha256(_opt_path.read_bytes()).hexdigest() == _out.get("sha256")
                  and hashlib.sha256((_src / "screenshot.png").read_bytes()).hexdigest() == _orig_sha
                  and _opt.get("crop", {}).get("applied") is False
                  and _opt.get("params", {}).get("format") == "webp"
                  and _opt.get("params", {}).get("mode") == "lossless"
                  and _opt.get("params", {}).get("max_width") == 0
                  and _opt.get("timings_ms", {}).get("encode_ms") is not None
                  and _opt.get("timings_ms", {}).get("total_ms") is not None,
                  _opt)
            check("default lossless optimized image keeps all text/UI pixels exactly",
                  _opt_decoded is not None
                  and _opt_decoded.convert("RGB").tobytes() == _fixture_rgb
                  and _out.get("bytes", 0) < len(_fixture_png))
            _first_opt_bytes = _opt_path.read_bytes()
            _repeat_opt = mod.optimize_screenshot_image(
                _src, options=mod.resolve_image_optimization_options(environ={}))
            check("repeated optimization fails closed without overwriting source/output",
                  _repeat_opt.get("status") == "fallback"
                  and hashlib.sha256((_src / "screenshot.png").read_bytes()).hexdigest() == _orig_sha
                  and _opt_path.read_bytes() == _first_opt_bytes)

            _resize = _new_fixture_dir(base, "resize")
            _resize_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_FORMAT": "png", "Q10CTL_IMAGE_MAX_WIDTH": "80",
                "Q10CTL_IMAGE_MAX_HEIGHT": "60"})
            _resize_opt = mod.optimize_screenshot_image(_resize, options=_resize_cfg)
            _resize_out = _resize_opt.get("output") or {}
            _resize_image = None
            if _resize_out:
                _resize_image = _PILImage.open(_resize / _resize_out["file"])
                _resize_image.load()
            check("optimization parameters override format and downscale bound",
                  _resize_opt.get("status") == "ok"
                  and _resize_out.get("format") == "png"
                  and _resize_out.get("file") == "screenshot.optimized.png"
                  and _resize_out.get("width") == 80 and _resize_out.get("height") == 48
                  and _resize_image is not None and _resize_image.size == (80, 48)
                  and _resize_opt.get("resize", {}).get("resampled") is True
                  and _resize_opt.get("crop", {}).get("applied") is False)

            _crop = _new_fixture_dir(base, "crop")
            _crop_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_CROP": "10,5,40,30"})
            _crop_opt = mod.optimize_screenshot_image(_crop, options=_crop_cfg)
            _crop_out = _crop_opt.get("output") or {}
            _crop_image = None
            if _crop_out:
                _crop_image = _PILImage.open(_crop / _crop_out["file"])
                _crop_image.load()
            _expected_crop_rgb = _fixture.crop((10, 5, 50, 35)).tobytes()
            check("explicit crop applies only to optimized copy and records rectangle",
                  _crop_opt.get("status") == "ok"
                  and _crop_opt.get("crop", {}).get("applied") is True
                  and _crop_opt.get("crop", {}).get("x") == 10
                  and _crop_opt.get("crop", {}).get("y") == 5
                  and _crop_opt.get("crop", {}).get("width") == 40
                  and _crop_opt.get("crop", {}).get("height") == 30
                  and _crop_out.get("width") == 40 and _crop_out.get("height") == 30
                  and _crop_image is not None
                  and _crop_image.convert("RGB").tobytes() == _expected_crop_rgb
                  and (_crop / "screenshot.png").read_bytes() == _fixture_png)

            _bar = _PILImage.new("RGB", (80, 60), "black")
            _bar_draw = _PILDraw.Draw(_bar)
            _bar_draw.rectangle([10, 8, 69, 51], fill=(20, 120, 220))
            _bar_rgb = _bar.tobytes()
            _bar_dir = base / "black-bars"
            _bar_dir.mkdir()
            (_bar_dir / "screenshot.png").write_bytes(
                mod.encode_png_rgb(80, 60, _bar_rgb))
            _bar_opt = mod.optimize_screenshot_image(
                _bar_dir, options=mod.resolve_image_optimization_options(environ={}))
            _bar_out = _bar_opt.get("output") or {}
            _bar_img = None
            if _bar_out:
                _bar_img = _PILImage.open(_bar_dir / _bar_out["file"])
                _bar_img.load()
            check("black borders are preserved by default (no image-guessing crop)",
                  _bar_opt.get("status") == "ok"
                  and _bar_opt.get("crop", {}).get("applied") is False
                  and _bar_out.get("width") == 80 and _bar_out.get("height") == 60
                  and _bar_img is not None
                  and _bar_img.convert("RGB").tobytes() == _bar_rgb)

            _bad_crop = _new_fixture_dir(base, "bad-crop")
            _bad_crop_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_CROP": "150,80,40,30"})
            _bad_crop_opt = mod.optimize_screenshot_image(_bad_crop, options=_bad_crop_cfg)
            _bad_crop_out = _bad_crop_opt.get("output") or {}
            check("out-of-bounds crop falls back to no crop and records reason",
                  _bad_crop_opt.get("status") == "ok"
                  and _bad_crop_opt.get("crop", {}).get("applied") is False
                  and "fallback to no crop" in (_bad_crop_opt.get("crop", {}).get("reason") or "")
                  and _bad_crop_out.get("width") == 160 and _bad_crop_out.get("height") == 96)

            _bad_syntax_dir = _new_fixture_dir(base, "bad-crop-syntax")
            _bad_syntax_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_CROP": "1,2,oops,4"})
            _bad_syntax_opt = mod.optimize_screenshot_image(
                _bad_syntax_dir, options=_bad_syntax_cfg)
            check("malformed crop configuration falls back to no crop",
                  _bad_syntax_cfg.get("crop") is None
                  and _bad_syntax_opt.get("status") == "ok"
                  and _bad_syntax_opt.get("crop", {}).get("applied") is False
                  and _bad_syntax_opt.get("crop", {}).get("reason"))

            _lossy = _new_fixture_dir(base, "lossy")
            _lossy_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_MODE": "lossy", "Q10CTL_IMAGE_QUALITY": "90"})
            _lossy_opt = mod.optimize_screenshot_image(_lossy, options=_lossy_cfg)
            _lossy_out = _lossy_opt.get("output") or {}
            _lossy_img = None
            if _lossy_out:
                _lossy_img = _PILImage.open(_lossy / _lossy_out["file"])
                _lossy_img.load()
            check("lossy WebP mode is configurable and produces decodable output",
                  _lossy_opt.get("status") == "ok"
                  and _lossy_out.get("format") == "webp"
                  and _lossy_out.get("mode") == "lossy"
                  and _lossy_out.get("lossless") is False
                  and _lossy_img is not None and _lossy_img.size == (160, 96)
                  and _lossy_opt.get("params", {}).get("quality") == 90)

            _disabled_dir = _new_fixture_dir(base, "disabled")
            _disabled_cfg = mod.image_optimization_config(
                types.SimpleNamespace(image_optimize=False))
            _disabled_opt = mod.optimize_screenshot_image(
                _disabled_dir, options=_disabled_cfg)
            check("optimization can be disabled without touching lossless original",
                  _disabled_opt.get("status") == "disabled"
                  and _disabled_opt.get("output") is None
                  and not list(_disabled_dir.glob("screenshot.optimized.*")))

            _jpeg_dir = _new_fixture_dir(base, "jpeg-lossy")
            _jpeg_cfg = mod.resolve_image_optimization_options(environ={
                "Q10CTL_IMAGE_FORMAT": "jpeg", "Q10CTL_IMAGE_MODE": "lossy",
                "Q10CTL_IMAGE_QUALITY": "85"})
            _jpeg_opt = mod.optimize_screenshot_image(_jpeg_dir, options=_jpeg_cfg)
            _jpeg_out = _jpeg_opt.get("output") or {}
            _jpeg_img = None
            if _jpeg_out:
                _jpeg_img = _PILImage.open(_jpeg_dir / _jpeg_out["file"])
                _jpeg_img.load()
            check("JPEG lossy output is produced and decodable when configured",
                  _jpeg_opt.get("status") == "ok"
                  and _jpeg_out.get("file") == "screenshot.optimized.jpg"
                  and _jpeg_out.get("format") == "jpeg"
                  and _jpeg_out.get("mode") == "lossy"
                  and _jpeg_out.get("media_type") == "image/jpeg"
                  and _jpeg_out.get("lossless") is False
                  and _jpeg_img is not None and _jpeg_img.format == "JPEG"
                  and _jpeg_img.size == (160, 96)
                  and (_jpeg_dir / "screenshot.png").read_bytes() == _fixture_png)

            _conflict_results = []
            for _cfmt, _cmode in (("png", "lossy"), ("jpeg", "lossless")):
                _cdir = _new_fixture_dir(base, "conflict-%s-%s" % (_cfmt, _cmode))
                _ccfg = mod.resolve_image_optimization_options(environ={
                    "Q10CTL_IMAGE_FORMAT": _cfmt, "Q10CTL_IMAGE_MODE": _cmode})
                _cres = mod.optimize_screenshot_image(_cdir, options=_ccfg)
                _conflict_results.append(
                    _cres.get("status") == "fallback"
                    and _cres.get("fallback") is True
                    and "requires" in (_cres.get("reason") or "")
                    and _cres.get("output") is None
                    and not list(_cdir.glob("screenshot.optimized.*"))
                    and (_cdir / "screenshot.png").read_bytes() == _fixture_png)
            check("unsupported format/mode combinations fail closed to fallback",
                  all(_conflict_results))

            _nopil_dir = _new_fixture_dir(base, "no-pillow")
            _old_load_pillow = mod._load_pillow_image
            try:
                mod._load_pillow_image = lambda: (
                    _ for _ in ()).throw(RuntimeError("Pillow unavailable test"))
                _nopil_opt = mod.optimize_screenshot_image(
                    _nopil_dir,
                    options=mod.resolve_image_optimization_options(environ={}))
            finally:
                mod._load_pillow_image = _old_load_pillow
            check("Pillow unavailable fails closed to lossless original fallback",
                  _nopil_opt.get("status") == "fallback"
                  and _nopil_opt.get("fallback") is True
                  and "Pillow" in (_nopil_opt.get("reason") or "")
                  and _nopil_opt.get("output") is None
                  and not list(_nopil_dir.glob("screenshot.optimized.*"))
                  and (_nopil_dir / "screenshot.png").read_bytes() == _fixture_png)

        with tempfile.TemporaryDirectory() as td:
            _rd = Path(td) / "fallback"
            _rd.mkdir()
            _old_opt_encode = mod._encode_optimized_image_bytes
            try:
                mod._encode_optimized_image_bytes = lambda *_a, **_k: (
                    _ for _ in ()).throw(RuntimeError("optimizer encoder boom"))
                _fb = mod.save_screenshot_artifact(
                    _rd, {"ok": True, "raw": _host_raw, "device_meta": _host_meta,
                          "duration_ms": 1.0},
                    mod.resolve_image_optimization_options(environ={}))
            finally:
                mod._encode_optimized_image_bytes = _old_opt_encode
            check("optimizer failure falls back to lossless original",
                  _fb.get("status") == "ok"
                  and _fb.get("optimization", {}).get("status") == "fallback"
                  and _fb.get("optimization", {}).get("fallback") is True
                  and "optimizer encoder boom" in (
                      _fb.get("optimization", {}).get("reason") or "")
                  and _fb.get("agent_image", {}).get("source") == "lossless_original"
                  and _fb.get("agent_image", {}).get("fallback") is True
                  and _fb.get("agent_image", {}).get("file") == "screenshot.png"
                  and (_rd / "screenshot.png").is_file()
                  and not list(_rd.glob("screenshot.optimized.*")))

        with tempfile.TemporaryDirectory() as td:
            _rd = Path(td) / "badcfg"
            _rd.mkdir()
            _bad_cfg = mod.image_optimization_config(
                environ={"Q10CTL_IMAGE_FORMAT": "bmp"})
            _bad_cfg_res = mod.save_screenshot_artifact(
                _rd, {"ok": True, "raw": _host_raw, "device_meta": _host_meta,
                      "duration_ms": 1.0}, _bad_cfg)
            check("invalid optimization configuration falls back to lossless original",
                  _bad_cfg_res.get("status") == "ok"
                  and _bad_cfg_res.get("optimization", {}).get("status") == "fallback"
                  and "configuration error" in (
                      _bad_cfg_res.get("optimization", {}).get("reason") or "")
                  and _bad_cfg_res.get("agent_image", {}).get("file") == "screenshot.png"
                  and not list(_rd.glob("screenshot.optimized.*")))

        with tempfile.TemporaryDirectory() as td:
            _rd = Path(td) / "disabled-artifact"
            _rd.mkdir()
            _disabled_cfg = mod.image_optimization_config(
                types.SimpleNamespace(image_optimize=False))
            _disabled_res = mod.save_screenshot_artifact(
                _rd, {"ok": True, "raw": _host_raw, "device_meta": _host_meta,
                      "duration_ms": 1.0}, _disabled_cfg)
            check("disabled optimization artifact exposes disabled_original agent image",
                  _disabled_res.get("status") == "ok"
                  and _disabled_res.get("optimization", {}).get("status") == "disabled"
                  and _disabled_res.get("agent_image", {}).get("status") == "disabled_original"
                  and _disabled_res.get("agent_image", {}).get("source") == "lossless_original"
                  and _disabled_res.get("agent_image", {}).get("fallback") is False
                  and _disabled_res.get("agent_image", {}).get("recommended_tool") == "read"
                  and _disabled_res.get("agent_image", {}).get("file") == "screenshot.png"
                  and (_rd / "screenshot.png").is_file()
                  and not list(_rd.glob("screenshot.optimized.*")))

    # Configuration override, provider/model decoupling and CLI validation.
    _default_img_cfg = mod.resolve_image_optimization_options(environ={})
    _provider_img_cfg = mod.resolve_image_optimization_options(environ={
        "OPENCODE_MODEL": "some-model", "OPENCODE_PROVIDER": "some-provider",
        "ANTHROPIC_API_KEY": "ignored"})
    _env_img_cfg = mod.resolve_image_optimization_options(environ={
        "Q10CTL_IMAGE_FORMAT": "jpeg", "Q10CTL_IMAGE_MODE": "lossy",
        "Q10CTL_IMAGE_QUALITY": "85", "Q10CTL_IMAGE_METHOD": "2",
        "Q10CTL_IMAGE_MAX_WIDTH": "64", "Q10CTL_IMAGE_MAX_HEIGHT": "48",
        "Q10CTL_IMAGE_CROP": "1,1,2,2"})
    _args_img_cfg = mod.resolve_image_optimization_options(
        types.SimpleNamespace(image_optimize=False, image_format="png",
                              image_mode="lossless", image_quality=77,
                              image_method=1, image_max_width=50,
                              image_max_height=40, image_crop="0,0,10,10"),
        environ={"Q10CTL_IMAGE_FORMAT": "webp", "Q10CTL_IMAGE_MODE": "lossy"})
    check("agent image defaults are conservative and provider/model independent",
          _default_img_cfg.get("enabled") is True
          and _default_img_cfg.get("format") == "webp"
          and _default_img_cfg.get("mode") == "lossless"
          and _default_img_cfg.get("max_width") == 0
          and _default_img_cfg.get("max_height") == 0
          and _default_img_cfg.get("crop") is None
          and _default_img_cfg == _provider_img_cfg
          and not any("provider" in k.lower() or "model" in k.lower()
                      for k in _default_img_cfg))
    check("environment and CLI optimization overrides work and CLI wins",
          _env_img_cfg.get("format") == "jpeg"
          and _env_img_cfg.get("mode") == "lossy"
          and _env_img_cfg.get("quality") == 85
          and _env_img_cfg.get("method") == 2
          and _env_img_cfg.get("max_width") == 64
          and _env_img_cfg.get("max_height") == 48
          and _env_img_cfg.get("crop") == [1, 1, 2, 2]
          and _args_img_cfg.get("enabled") is False
          and _args_img_cfg.get("format") == "png"
          and _args_img_cfg.get("mode") == "lossless"
          and _args_img_cfg.get("quality") == 77
          and _args_img_cfg.get("method") == 1
          and _args_img_cfg.get("max_width") == 50
          and _args_img_cfg.get("max_height") == 40
          and _args_img_cfg.get("crop") == [0, 0, 10, 10])
    _invalid_cli_img = mod.main([
        "screenshot", "--label", "unit-invalid-img", "--image-quality", "0",
        "--json"])
    check("invalid CLI image option rejected before device access",
          _invalid_cli_img == 2)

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

    # Shared bounded touch engine + click/swipe/drag/multitouch commands.
    click_events = mod.build_click_events(580, 695, 80)
    check("build_click_events produces single-pointer down/hold/up lifecycle",
          click_events == [
              {"op": "down", "id": 0, "x": 580, "y": 695, "delay_ms": 80},
              {"op": "up", "id": 0, "x": 580, "y": 695, "delay_ms": 0}],
          click_events)
    touch_script = mod.build_touch_events_script(click_events)
    compile(touch_script, "<q10ctl-touch-helper>", "exec")
    check("shared touch helper compiles and sets ordered touch/release properties",
          'KIND_BY_OP = {"down": 100, "move": 101, "up": 102}' in touch_script
          and "(73, touch_id)" in touch_script and "(112, 0)" in touch_script
          and "(35, pos)" in touch_script and "(41, pos)" in touch_script
          and "(40, size)" in touch_script and "(42, size)" in touch_script
          and touch_script.index("(47, kind)") < touch_script.index("(35, pos)")
          and '"op": "down"' in touch_script and '"x": 580' in touch_script
          and 'active[touch_id] = (x, y)' in touch_script
          and 'for touch_id in sorted(active.keys()):' in touch_script
          and 'inject("up", x, y, touch_id, 0)' in touch_script
          and '"planned_events": len(EVENTS)' in touch_script)
    bad_click = False
    try:
        mod.build_touch_script(-1, 0, 80)
    except ValueError:
        bad_click = True
    check("build_touch_script rejects out-of-range coordinates", bad_click)

    # Execute the generated helper against a fake libscreen to verify the real
    # event sequence, property values and partial-failure release cleanup.
    host_multi = mod.build_multitouch_events(
        [(0, 100, 100), (1, 500, 100)], {0: (300, 100)}, 0, 2, 0, 0)
    host_multi_script = mod.build_touch_events_script(host_multi)
    code_ok, meta_ok, injected_ok = run_touch_script_host(host_multi_script)
    check("generated touch helper executes ordered multi-pointer event lifecycle",
          code_ok == 0 and meta_ok.get("ok") is True
          and meta_ok.get("planned_events") == 6
          and len(meta_ok.get("events", [])) == 6
          and [p.get(47) for p in injected_ok] == [100, 100, 101, 101, 102, 102]
          and [p.get(73) for p in injected_ok] == [0, 1, 0, 0, 0, 1]
          and all(p.get(10) == 10 and p.get(112) == 0 and p.get(76) == 1
                  and p.get(77) == 1 and isinstance(p.get(79), int)
                  for p in injected_ok)
          and injected_ok[0].get(41) == (100, 100)
          and injected_ok[0].get(35) == (100, 100)
          and injected_ok[0].get(40) == (5, 5)
          and injected_ok[0].get(42) == (5, 5)
          and injected_ok[2].get(41) == (200, 100)
          and injected_ok[3].get(41) == (300, 100),
          (code_ok, meta_ok, injected_ok))
    code_fail, meta_fail, injected_fail = run_touch_script_host(
        host_multi_script,
        lambda p: p.get(47) == 100 and p.get(73) == 1)
    check("failed second pointer down still releases every attempted pointer",
          code_fail == 1 and meta_fail.get("ok") is False
          and "inject down failed for touch 1" in (meta_fail.get("error") or "")
          and [e["type"] for e in meta_fail["events"]] == ["down", "down", "up", "up"]
          and [e["touch_id"] for e in meta_fail["events"]] == [0, 1, 0, 1]
          and [e["rc"] for e in meta_fail["events"]] == [0, -1, 0, 0]
          and [p.get(47) for p in injected_fail] == [100, 100, 102, 102]
          and [p.get(73) for p in injected_fail] == [0, 1, 0, 1],
          (code_fail, meta_fail, injected_fail))
    code_cfail, meta_cfail, injected_cfail = run_touch_script_host(
        host_multi_script,
        lambda p: ((p.get(47) == 100 and p.get(73) == 1)
                   or (p.get(47) == 102 and p.get(73) == 0)))
    check("cleanup release failure is recorded and helper fails closed",
          code_cfail == 1 and meta_cfail.get("ok") is False
          and [e["type"] for e in meta_cfail["events"]] == ["down", "down", "up", "up"]
          and [e["rc"] for e in meta_cfail["events"]] == [0, -1, -1, 0]
          and [p.get(47) for p in injected_cfail] == [100, 100, 102, 102],
          (code_cfail, meta_cfail, injected_cfail))

    # Point/path parsers and geometry builders.
    check("parse_touch_point/path accept bounded integer geometry",
          mod.parse_touch_point("360,155") == (360, 155)
          and mod.parse_touch_path("10,10; 20,30 ;40,50") == [(10, 10), (20, 30), (40, 50)])
    for bad_point in ("1", "1,2,3", "-1,2", "1,5000", "a,b"):
        rejected = False
        try:
            mod.parse_touch_point(bad_point)
        except ValueError:
            rejected = True
        check("parse_touch_point rejects %r" % bad_point, rejected)
    for bad_path in ("", "1,2", "1,2;;3,4", ";", "1,2;5000,2"):
        rejected = False
        try:
            mod.parse_touch_path(bad_path)
        except ValueError:
            rejected = True
        check("parse_touch_path rejects %r" % bad_path, rejected)
    too_many = ";".join("%d,0" % i for i in range(mod.TOUCH_WAYPOINTS_MAX + 1))
    rejected = False
    try:
        mod.parse_touch_path(too_many)
    except ValueError:
        rejected = True
    check("parse_touch_path rejects more than max waypoints", rejected)

    swipe_events = mod.build_path_events([(0, 0), (100, 50)], 300, 6, 0, 0)
    swipe_moves = [e for e in swipe_events if e["op"] == "move"]
    check("linear swipe interpolates bounded moves with exact endpoints/duration",
          len(swipe_events) == 8
          and swipe_events[0] == {"op": "down", "id": 0, "x": 0, "y": 0, "delay_ms": 0}
          and swipe_events[-1] == {"op": "up", "id": 0, "x": 100, "y": 50, "delay_ms": 0}
          and len(swipe_moves) == 6
          and swipe_moves[0]["x"] == 17 and swipe_moves[0]["y"] == 8
          and swipe_moves[-1]["x"] == 100 and swipe_moves[-1]["y"] == 50
          and sum(e["delay_ms"] for e in swipe_events) == 300
          and all(a["x"] <= b["x"] and a["y"] <= b["y"]
                  for a, b in zip(swipe_moves, swipe_moves[1:])),
          swipe_events)
    path_events = mod.build_path_events([(0, 0), (100, 0), (100, 50)], 400, 4, 0, 0)
    path_moves = [e for e in path_events if e["op"] == "move"]
    check("multi-waypoint path passes through each waypoint and ends at target",
          len(path_moves) == 4
          and (100, 0) in [(e["x"], e["y"]) for e in path_moves]
          and (path_moves[-1]["x"], path_moves[-1]["y"]) == (100, 50)
          and sum(e["delay_ms"] for e in path_events) == 400,
          path_events)
    min_path_events = mod.build_path_events([(0, 0), (50, 0), (50, 50)], 100, 1, 0, 0)
    check("path with fewer requested steps than segments still reaches waypoints",
          len([e for e in min_path_events if e["op"] == "move"]) == 2
          and (min_path_events[-1]["x"], min_path_events[-1]["y"]) == (50, 50))
    drag_events = mod.build_path_events([(10, 10), (110, 10)], 200, 4, 700, 150)
    drag_moves = [e for e in drag_events if e["op"] == "move"]
    check("drag/long-press-move preserves start hold, movement, end hold",
          len(drag_events) == 6
          and drag_events[0]["delay_ms"] == 700
          and drag_moves[-1]["delay_ms"] == 50 + 150
          and sum(e["delay_ms"] for e in drag_events) == 700 + 200 + 150
          and drag_events[-1] == {"op": "up", "id": 0, "x": 110, "y": 10, "delay_ms": 0},
          drag_events)

    # Validate builder limits and rejection paths (no weakening of bounds).
    for bad_events in ([], [{"op": "bogus", "id": 0, "x": 0, "y": 0, "delay_ms": 0}],
                       [{"op": "down", "id": 8, "x": 0, "y": 0, "delay_ms": 0}],
                       [{"op": "down", "id": 0, "x": 4096, "y": 0, "delay_ms": 0}],
                       [{"op": "down", "id": 0, "x": 0, "y": 0, "delay_ms": 6000}]):
        rejected = False
        try:
            mod.build_touch_events_script(bad_events)
        except ValueError:
            rejected = True
        check("touch event script rejects invalid event list %r" % (bad_events[:1],), rejected)
    overlong = [{"op": "down", "id": 0, "x": 0, "y": 0, "delay_ms": 5000},
                {"op": "move", "id": 0, "x": 1, "y": 1, "delay_ms": 5000},
                {"op": "move", "id": 0, "x": 2, "y": 2, "delay_ms": 5000},
                {"op": "up", "id": 0, "x": 2, "y": 2, "delay_ms": 1}]
    rejected = False
    try:
        mod.build_touch_events_script(overlong)
    except ValueError:
        rejected = True
    check("touch event script rejects total duration over safety cap", rejected)

    multi_events = mod.build_multitouch_events(
        [(0, 100, 100), (1, 500, 100)], {0: (300, 100), 1: (300, 400)},
        400, 4, 120, 50)
    check("multitouch updates all pointers down before moves and up after moves",
          [e["op"] for e in multi_events[:2]] == ["down", "down"]
          and [e["id"] for e in multi_events[:2]] == [0, 1]
          and multi_events[0]["delay_ms"] == 0 and multi_events[1]["delay_ms"] == 120
          and [e["op"] for e in multi_events[-2:]] == ["up", "up"]
          and [e["id"] for e in multi_events[-2:]] == [0, 1]
          and (multi_events[-2]["x"], multi_events[-2]["y"]) == (300, 100)
          and (multi_events[-1]["x"], multi_events[-1]["y"]) == (300, 400)
          and len(multi_events) == 2 + 4 * 2 + 2
          and sum(e["delay_ms"] for e in multi_events) == 120 + 400 + 50
          and any(e["id"] == 0 and e["x"] == 150 and e["y"] == 100
                  for e in multi_events)
          and any(e["id"] == 1 and e["x"] == 450 and e["y"] == 175
                  for e in multi_events),
          multi_events)
    static_multi = mod.build_multitouch_events(
        [(2, 10, 20), (5, 30, 40)], {}, 0, 4, 100, 50)
    check("static multitouch preserves explicit ids/order and coordinated release",
          [(e["op"], e["id"]) for e in static_multi] ==
          [("down", 2), ("down", 5), ("up", 2), ("up", 5)]
          and sum(e["delay_ms"] for e in static_multi) == 150
          and (static_multi[-2]["x"], static_multi[-2]["y"]) == (10, 20)
          and (static_multi[-1]["x"], static_multi[-1]["y"]) == (30, 40),
          static_multi)
    for bad_multi, bad_targets, label in [
        ([(0, 10, 10), (0, 20, 20)], {}, "duplicate pointer id"),
        ([(0, 10, 10)], {1: (20, 20)}, "unknown target pointer id"),
        ([(i, 10, 10) for i in range(mod.TOUCH_MAX_POINTERS + 1)], {}, "too many pointers"),
    ]:
        rejected = False
        try:
            mod.build_multitouch_events(bad_multi, bad_targets, 100, 2, 0, 0)
        except ValueError:
            rejected = True
        check("multitouch rejects %s" % label, rejected)
    for bad_kwargs, label in [
        (([(0, 0), (10, 10)], -1, 2, 0, 0), "negative duration"),
        (([(0, 0), (10, 10)], 5001, 2, 0, 0), "duration over max"),
        (([(0, 0), (10, 10)], 100, 0, 0, 0), "steps below min"),
        (([(0, 0), (10, 10)], 100, 33, 0, 0), "steps over max"),
        (([(0, 0), (10, 10)], 100, 2, -1, 0), "negative hold"),
    ]:
        rejected = False
        try:
            mod.build_path_events(*bad_kwargs)
        except ValueError:
            rejected = True
        check("path builder rejects %s" % label, rejected)

    # Command argument validation and mocked device command paths.
    called = {"connect": 0}
    old_connect = mod.connect
    mod.connect = lambda: (called.__setitem__("connect", 1) or ({"host": "x"}, True))
    try:
        rc_badclick = mod.cmd_click(types.SimpleNamespace(
            x=5000, y=0, hold_ms=80, label="bad-click", json=True))
        bad_swipe_ns = types.SimpleNamespace(
            from_point=None, to_point=None, path=None, duration_ms=300, steps=12,
            hold_ms=0, end_hold_ms=0, label="bad", json=True)
        rc_badswipe = mod.cmd_swipe(bad_swipe_ns)
        bad_swipe_both = types.SimpleNamespace(
            from_point="1,1", to_point="2,2", path="1,1;2,2", duration_ms=300,
            steps=12, hold_ms=0, end_hold_ms=0, label="bad", json=True)
        rc_badboth = mod.cmd_swipe(bad_swipe_both)
        bad_multi_ns = types.SimpleNamespace(
            pointer=[], move=[], duration_ms=300, steps=12, hold_ms=0,
            end_hold_ms=0, label="bad", json=True)
        rc_badmulti = mod.cmd_multitouch(bad_multi_ns)
        bad_multi_dup = types.SimpleNamespace(
            pointer=["0:1,1", "0:2,2"], move=[], duration_ms=300, steps=12,
            hold_ms=0, end_hold_ms=0, label="bad", json=True)
        rc_badmulti_dup = mod.cmd_multitouch(bad_multi_dup)
    finally:
        mod.connect = old_connect
    check("cmd_click invalid coordinates exit 2 without device connect",
          rc_badclick == 2 and called["connect"] == 0, (rc_badclick, called))
    check("invalid swipe/multitouch arguments exit 2 without device connect",
          rc_badswipe == 2 and rc_badboth == 2 and rc_badmulti == 2
          and rc_badmulti_dup == 2 and called["connect"] == 0,
          (rc_badswipe, rc_badboth, rc_badmulti, rc_badmulti_dup, called))

    def run_touch_cmd_with_fake(command, fn, ns, meta_override=None):
        old_connect = mod.connect
        old_raw = mod.run_plink_raw
        old_audit = mod.INPUT_EVENTS_PATH
        old_stdout = sys.stdout
        with tempfile.TemporaryDirectory() as td:
            mod.INPUT_EVENTS_PATH = Path(td) / "input-events.jsonl"
            mod.connect = lambda: ({"host": "192.168.123.108"}, True)
            seen = {}
            def fake(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
                seen["remote_cmd"] = cmd
                seen["script"] = stdin_bytes.decode("utf-8")
                script_events = []
                for line in seen["script"].splitlines():
                    if line.startswith("EVENTS = "):
                        script_events = json.loads(line[len("EVENTS = "):])
                        break
                seen["events"] = script_events
                meta = meta_override or {
                    "ok": True, "context_flags": 2, "context_name": "input_provider",
                    "display_count": 2,
                    "events": [{"type": e["op"], "event_type": 100, "touch_id": e["id"],
                                "x": e["x"], "y": e["y"], "rc": 0,
                                "seq": 1000 + i} for i, e in enumerate(script_events)]}
                return 0, json.dumps(meta) + "\n", ""
            mod.run_plink_raw = fake
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    rc = command(ns)
            finally:
                mod.connect = old_connect
                mod.run_plink_raw = old_raw
                mod.INPUT_EVENTS_PATH = old_audit
                sys.stdout = old_stdout
            raw = buf.getvalue()
            audit_path = Path(td) / "input-events.jsonl"
            audit = [json.loads(x) for x in audit_path.read_text().splitlines()] \
                if audit_path.exists() else []
            return rc, raw, seen, audit

    click_ns = types.SimpleNamespace(x=580, y=695, hold_ms=80, label="unit-click", json=True)
    rc_click, raw_click, seen_click, click_audit = run_touch_cmd_with_fake(
        mod.cmd_click, None, click_ns)
    click_res = json.loads(raw_click)
    check("cmd_click injects touch/release via root bootstrap and audits result",
          rc_click == 0 and click_res.get("ok") is True
          and click_res.get("kind") == "click-event"
          and click_res.get("x") == 580 and click_res.get("y") == 695
          and len(click_res.get("events", [])) == 2
          and click_res.get("planned_events") == 2
          and seen_click.get("remote_cmd") == mod.ROOT_PYTHON_REMOTE
          and [e["op"] for e in seen_click.get("events", [])] == ["down", "up"]
          and seen_click["events"][0]["delay_ms"] == 80
          and len(click_audit) == 1
          and click_audit[0].get("schema") == "q10ctl/click-event/1"
          and click_audit[0].get("label") == "unit-click",
          (rc_click, click_res, seen_click, click_audit))

    swipe_ns = types.SimpleNamespace(
        from_point="10,10", to_point="110,50", path=None, duration_ms=200, steps=4,
        hold_ms=50, end_hold_ms=60, label="unit-swipe", json=True)
    rc_swipe, raw_swipe, seen_swipe, swipe_audit = run_touch_cmd_with_fake(
        mod.cmd_swipe, None, swipe_ns)
    swipe_res = json.loads(raw_swipe)
    swipe_script = seen_swipe.get("script", "")
    check("cmd_swipe sends path down/move/up events and writes touch-event audit",
          rc_swipe == 0 and swipe_res.get("ok") is True
          and swipe_res.get("kind") == "touch-event"
          and swipe_res.get("gesture") == "swipe"
          and swipe_res.get("points") == [[10, 10], [110, 50]]
          and swipe_res.get("planned_events") == 6
          and swipe_res.get("gesture_duration_ms") == 200
          and isinstance(swipe_res.get("duration_ms"), (int, float))
          and len(swipe_res.get("events", [])) == 6
          and seen_swipe.get("remote_cmd") == mod.ROOT_PYTHON_REMOTE
          and [e["op"] for e in seen_swipe.get("events", [])] ==
              ["down", "move", "move", "move", "move", "up"]
          and seen_swipe["events"][0]["delay_ms"] == 50
          and sum(e["delay_ms"] for e in seen_swipe["events"]) == 310
          and "KIND_BY_OP" in swipe_script
          and len(swipe_audit) == 1
          and swipe_audit[0].get("schema") == "q10ctl/touch-event/1"
          and swipe_audit[0].get("gesture") == "swipe"
          and swipe_audit[0].get("label") == "unit-swipe",
          (rc_swipe, swipe_res, seen_swipe, swipe_audit))

    drag_ns = types.SimpleNamespace(
        from_point="10,10", to_point="110,10", path=None, duration_ms=200, steps=4,
        hold_ms=700, end_hold_ms=100, label="unit-drag", json=True)
    rc_drag, raw_drag, seen_drag, drag_audit = run_touch_cmd_with_fake(
        mod.cmd_drag, None, drag_ns)
    drag_res = json.loads(raw_drag)
    check("cmd_drag supports long-press movement and audits gesture",
          rc_drag == 0 and drag_res.get("gesture") == "drag"
          and drag_res.get("gesture_duration_ms") == 200
          and isinstance(drag_res.get("duration_ms"), (int, float))
          and drag_res.get("hold_ms") == 700 and drag_res.get("end_hold_ms") == 100
          and seen_drag["events"][0]["delay_ms"] == 700
          and sum(e["delay_ms"] for e in seen_drag["events"]) == 1000
          and len(drag_audit) == 1
          and drag_audit[0].get("schema") == "q10ctl/touch-event/1"
          and drag_audit[0].get("gesture") == "drag",
          (rc_drag, drag_res, seen_drag, drag_audit))

    multi_ns = types.SimpleNamespace(
        pointer=["0:100,100", "1:500,100"], move=["0:300,100", "1:300,400"],
        duration_ms=200, steps=2, hold_ms=100, end_hold_ms=50,
        label="unit-multi", json=True)
    rc_multi, raw_multi, seen_multi, multi_audit = run_touch_cmd_with_fake(
        mod.cmd_multitouch, None, multi_ns)
    multi_res = json.loads(raw_multi)
    multi_ev = seen_multi.get("events", [])
    check("cmd_multitouch sends independent pointer down/move/up lifecycle and audits",
          rc_multi == 0 and multi_res.get("ok") is True
          and multi_res.get("kind") == "touch-event"
          and multi_res.get("gesture") == "multitouch"
          and multi_res.get("pointers") == [[0, 100, 100], [1, 500, 100]]
          and multi_res.get("targets") == {"0": [300, 100], "1": [300, 400]}
          and multi_res.get("planned_events") == 8
          and multi_res.get("gesture_duration_ms") == 200
          and isinstance(multi_res.get("duration_ms"), (int, float))
          and len(multi_res.get("events", [])) == 8
          and [e["op"] for e in multi_ev] ==
              ["down", "down", "move", "move", "move", "move", "up", "up"]
          and [e["id"] for e in multi_ev] == [0, 1, 0, 1, 0, 1, 0, 1]
          and sum(e["delay_ms"] for e in multi_ev) == 100 + 200 + 50
          and (multi_ev[-2]["x"], multi_ev[-2]["y"]) == (300, 100)
          and (multi_ev[-1]["x"], multi_ev[-1]["y"]) == (300, 400)
          and len(multi_audit) == 1
          and multi_audit[0].get("schema") == "q10ctl/touch-event/1"
          and multi_audit[0].get("gesture") == "multitouch"
          and multi_audit[0].get("label") == "unit-multi",
          (rc_multi, multi_res, seen_multi, multi_audit))

    # Helper failure must surface as non-OK and fail closed on audit write error.
    rc_fail, raw_fail, _, fail_audit = run_touch_cmd_with_fake(
        mod.cmd_click, None, click_ns,
        meta_override={"ok": False, "context_flags": 2, "context_name": "input_provider",
                       "display_count": 2,
                       "events": [{"type": "down", "event_type": 100, "touch_id": 0,
                                   "x": 580, "y": 695, "rc": -1, "seq": 1000},
                                  {"type": "up", "event_type": 102, "touch_id": 0,
                                   "x": 580, "y": 695, "rc": 0, "seq": 1001}],
                       "error": "inject down failed for touch 0"})
    fail_res = json.loads(raw_fail)
    check("touch helper failure returns non-OK with error and preserves audit",
          rc_fail == 1 and fail_res.get("ok") is False
          and "inject down failed" in (fail_res.get("error") or "")
          and len(fail_res.get("events", [])) == 2
          and len(fail_audit) == 1 and fail_audit[0].get("ok") is False,
          (rc_fail, fail_res, fail_audit))

    old_connect = mod.connect
    old_raw = mod.run_plink_raw
    old_audit = mod.INPUT_EVENTS_PATH
    old_append = mod.append_input_event
    old_stdout = sys.stdout
    with tempfile.TemporaryDirectory() as td:
        mod.INPUT_EVENTS_PATH = Path(td) / "input-events.jsonl"
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        def fake_ok(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
            meta = {"ok": True, "context_flags": 2, "context_name": "input_provider",
                    "display_count": 2, "events": []}
            return 0, json.dumps(meta) + "\n", ""
        mod.run_plink_raw = fake_ok
        mod.append_input_event = lambda _record: "disk full"
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_audit_fail = mod.cmd_multitouch(types.SimpleNamespace(
                    pointer=["0:100,100"], move=[], duration_ms=200, steps=2,
                    hold_ms=50, end_hold_ms=0, label="audit-fail", json=True))
        finally:
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            mod.INPUT_EVENTS_PATH = old_audit
            mod.append_input_event = old_append
            sys.stdout = old_stdout
        audit_fail_res = json.loads(buf.getvalue())
    check("touch gesture fails closed when audit write fails",
          rc_audit_fail == 1 and audit_fail_res.get("ok") is False
          and audit_fail_res.get("audit_error") == "disk full",
          (rc_audit_fail, audit_fail_res))

    # Transport errors return structured non-OK results.
    old_raw = mod.run_plink_raw
    def fake_transport_fail(*_a, **_kw):
        raise RuntimeError("plink timeout")
    mod.run_plink_raw = fake_transport_fail
    try:
        transport_res = mod.run_root_touch("192.168.123.108", click_events)
    finally:
        mod.run_plink_raw = old_raw
    check("touch transport error returns non-OK structured result",
          transport_res.get("ok") is False
          and "transport error" in (transport_res.get("error") or "")
          and transport_res.get("events") == [],
          transport_res)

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

    # keep-awake script generation/parsing/command.
    kwa_script = mod.build_keep_awake_script(5)
    compile(kwa_script, "<keep-awake-helper>", "exec")
    check("keep-awake script is valid bounded Python with required property order",
          "DURATION_S = 5" in kwa_script
          and "HEARTBEAT_S = 1.0" in kwa_script
          and "ZORDER = 100000" in kwa_script
          and "create_context(byref(ctx), 1)" in kwa_script
          and "setp(103, [1])" in kwa_script
          and "setp(54, [ZORDER])" in kwa_script
          and "setp(51, [1])" in kwa_script
          and "setp(80, [1])" in kwa_script
          and "setp(46, [3])" in kwa_script
          and "setp(16, [255])" in kwa_script
          and "ctypes.memset(ptr.value, 0, stride.value * 16)" in kwa_script
          and "setp(54, [ZORDER])\n        setp(51, [1])\n        rc = flush_ctx(ctx, 0)" in kwa_script
          and "Q10CTL_KEEP_AWAKE_READY=" in kwa_script
          and "Q10CTL_KEEP_AWAKE_DONE=" in kwa_script
          and "keep_awakes_after_cleanup" in kwa_script
          and "os.getppid() != parent0" in kwa_script,
          kwa_script[:400])
    for bad_dur in (0, -1, mod.KEEP_AWAKE_DURATION_MAX + 1, "5", True):
        ok_bad = False
        try:
            mod.build_keep_awake_script(bad_dur)
        except ValueError:
            ok_bad = True
        check("keep-awake rejects invalid duration %r" % (bad_dur,), ok_bad)

    # Execute the generated helper against a fake libscreen/time/signal to
    # verify real property order, post reapply/flush, buffer zeroing and cleanup.
    helper_script = mod.build_keep_awake_script(2)
    code_ok, ready_h, done_h, st_ok = run_keep_awake_script_fake(helper_script)
    expected_props = [
        (103, [1]), (54, [100000]), (51, [1]), (14, [8]), (48, [14]),
        (5, [16, 16]), (40, [16, 16]), (35, [0, 0]), (46, [3]),
        (57, [2]), (80, [1]), (16, [255]),
    ]
    set_events = [e for e in st_ok["events"] if e[0] == "set"]
    post_idx = next((i for i, e in enumerate(st_ok["events"]) if e[0] == "post"), -1)
    post_events = st_ok["events"][post_idx + 1:post_idx + 4] if post_idx >= 0 else []
    check("keep-awake helper fake lifecycle applies required props/post/flush and cleans up",
          code_ok == 0
          and isinstance(ready_h, dict) and ready_h.get("ok") is True
          and ready_h.get("keep_awakes_before") == 0
          and ready_h.get("keep_awakes_after") == 1
          and isinstance(done_h, dict) and done_h.get("ok") is True
          and done_h.get("close_reason", done_h.get("stop_reason")) == "duration"
          and done_h.get("window_destroyed") is True
          and done_h.get("context_destroyed") is True
          and done_h.get("cleanup_baseline_confirmed") is True
          and done_h.get("keep_awakes_after_cleanup") == 0
          and set_events[:len(expected_props)] == [("set", p, v) for p, v in expected_props]
          and post_idx >= 0
          and post_events == [("set", 54, [100000]), ("set", 51, [1]), ("flush", 0)]
          and st_ok["memset"] == [(4096, 0, 64 * 16)]
          and st_ok["ctx_count"] == 2
          and st_ok["contexts_destroyed"] == 2
          and st_ok["events"].index(("destroy_window",)) < st_ok["events"].index(("create_context", 2)),
          (code_ok, ready_h, done_h, st_ok["events"], st_ok["memset"]))

    code_stale, ready_s, done_s, st_s = run_keep_awake_script_fake(
        helper_script, cleanup_mode="stale")
    check("keep-awake helper fails closed when cleanup KEEP_AWAKES != baseline",
          code_stale == 1 and isinstance(done_s, dict)
          and done_s.get("ok") is False
          and done_s.get("cleanup_baseline_confirmed") is False
          and done_s.get("keep_awakes_after_cleanup") == 1
          and "did not return to baseline" in (done_s.get("error") or ""),
          (code_stale, done_s))

    code_qf, ready_q, done_q, st_q = run_keep_awake_script_fake(
        helper_script, cleanup_query_fails=True)
    check("keep-awake helper fails closed when cleanup query fails",
          code_qf == 1 and isinstance(done_q, dict)
          and done_q.get("ok") is False
          and done_q.get("cleanup_baseline_confirmed") is False
          and "keep_awakes_after_cleanup" not in done_q
          and "cleanup query" in (done_q.get("error") or ""))

    code_dw, ready_dw, done_dw, st_dw = run_keep_awake_script_fake(
        helper_script, destroy_window_rc=-1)
    check("keep-awake helper fails closed when destroy_window returns nonzero",
          code_dw == 1 and isinstance(done_dw, dict)
          and done_dw.get("ok") is False
          and done_dw.get("window_destroyed") is False
          and "destroy_window failed rc=-1" in (done_dw.get("error") or ""),
          (code_dw, done_dw))

    code_dc, ready_dc, done_dc, st_dc = run_keep_awake_script_fake(
        helper_script, destroy_context_rc=-1)
    check("keep-awake helper fails closed when destroy_context returns nonzero",
          code_dc == 1 and isinstance(done_dc, dict)
          and done_dc.get("ok") is False
          and done_dc.get("window_destroyed") is True
          and done_dc.get("context_destroyed") is False
          and "destroy_context failed rc=-1" in (done_dc.get("error") or ""),
          (code_dc, done_dc))

    code_cd, ready_cd, done_cd, st_cd = run_keep_awake_script_fake(
        helper_script, cleanup_destroy_context_rc=-1)
    check("keep-awake helper fails closed when cleanup query context destroy fails",
          code_cd == 1 and isinstance(done_cd, dict)
          and done_cd.get("ok") is False
          and done_cd.get("window_destroyed") is True
          and done_cd.get("context_destroyed") is True
          and done_cd.get("cleanup_baseline_confirmed") is False
          and "cleanup query destroy_context failed rc=-1" in (done_cd.get("error") or ""),
          (code_cd, done_cd))
    ready_out = {
        "ok": True, "pid": 123, "ppid": 7, "duration_s": 5,
        "keep_awakes_before": 0, "keep_awakes_after": 1,
        "context_created": True, "window_created": True,
    }
    done_out = dict(ready_out, window_destroyed=True, context_destroyed=True,
                    cleanup_baseline_confirmed=True,
                    keep_awakes_after_cleanup=0, stop_reason="duration")
    raw_out = ("Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready_out) + "\n\n" +
               "Q10CTL_KEEP_AWAKE_DONE=" + json.dumps(done_out) + "\n")
    parsed_ready, parsed_done = mod.parse_keep_awake_output(raw_out)
    check("keep-awake output parser extracts READY and DONE records",
          parsed_ready == ready_out and parsed_done == done_out
          and mod.parse_keep_awake_output("no markers") == (None, None))

    old_connect = mod.connect
    old_raw = mod.run_plink_raw
    old_emit = mod.emit
    old_stdout = sys.stdout
    seen = {}
    mod.connect = lambda: ({"host": "192.168.123.108"}, True)
    def fake_ka_raw(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
        seen["host"] = host
        seen["cmd"] = cmd
        seen["script"] = stdin_bytes.decode("utf-8")
        seen["timeout"] = timeout
        return 0, raw_out, ""
    mod.run_plink_raw = fake_ka_raw
    mod.emit = lambda result, as_json: print(json.dumps(result))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc_ka = mod.cmd_keep_awake(types.SimpleNamespace(
                duration=5, label="unit-keep-awake", json=True))
    finally:
        mod.connect = old_connect
        mod.run_plink_raw = old_raw
        mod.emit = old_emit
        sys.stdout = old_stdout
    ka_res = json.loads(buf.getvalue())
    check("cmd_keep_awake runs helper, verifies ready/done and cleanup baseline",
          rc_ka == 0 and ka_res.get("ok") is True
          and ka_res.get("kind") == "keep-awake-event"
          and ka_res.get("label") == "unit-keep-awake"
          and ka_res.get("duration_s") == 5
          and ka_res.get("ready") == ready_out
          and ka_res.get("done") == done_out
          and seen.get("host") == "192.168.123.108"
          and seen.get("cmd") == mod.ROOT_PYTHON_REMOTE
          and seen.get("timeout") == 5 + mod.KEEP_AWAKE_TIMEOUT_MARGIN
          and "DURATION_S = 5" in seen.get("script", ""),
          (rc_ka, ka_res, seen))

    # keep-awake failures and bad cleanup must fail closed.
    for name, raw, rc_exp in (
        ("not-ready", "Q10CTL_KEEP_AWAKE_DONE=" + json.dumps(
            dict(done_out, ok=False, error="window not counted")) + "\n", 1),
        ("cleanup-incomplete", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready_out) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(
             dict(done_out, window_destroyed=False)) + "\n", 1),
        ("baseline-not-restored", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready_out) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(
             dict(done_out, keep_awakes_after_cleanup=1)) + "\n", 1),
        ("cleanup-confirmed-missing", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready_out) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(
             {k: v for k, v in done_out.items()
              if k != "cleanup_baseline_confirmed"}) + "\n", 1),
        ("cleanup-read-missing", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(ready_out) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(
             {k: v for k, v in done_out.items()
              if k != "keep_awakes_after_cleanup"}) + "\n", 1),
        ("cleanup-below-baseline", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(
             dict(ready_out, keep_awakes_before=2, keep_awakes_after=3)) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(
             dict(done_out, keep_awakes_before=2, keep_awakes_after=3,
                  keep_awakes_after_cleanup=1)) + "\n", 1),
        ("ready-baseline-missing", "Q10CTL_KEEP_AWAKE_READY=" + json.dumps(
             {k: v for k, v in ready_out.items() if k != "keep_awakes_before"}) +
         "\nQ10CTL_KEEP_AWAKE_DONE=" + json.dumps(done_out) + "\n", 1),
    ):
        mod.connect = lambda: ({"host": "192.168.123.108"}, True)
        mod.run_plink_raw = lambda host, cmd, stdin_bytes=None, timeout=None, stdout_path=None, _raw=raw: (0, _raw, "")
        mod.emit = lambda result, as_json: print(json.dumps(result))
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc_fail_ka = mod.cmd_keep_awake(types.SimpleNamespace(
                    duration=5, label="unit-ka-" + name, json=True))
        finally:
            mod.connect = old_connect
            mod.run_plink_raw = old_raw
            mod.emit = old_emit
            sys.stdout = old_stdout
        fail_ka = json.loads(buf.getvalue())
        check("cmd_keep_awake fails closed on %s" % name,
              rc_fail_ka == rc_exp and fail_ka.get("ok") is False
              and bool(fail_ka.get("error")), (rc_fail_ka, fail_ka))
    mod.connect = lambda: ({"host": None}, False)
    mod.emit = lambda result, as_json: print(json.dumps(result))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc_unreach = mod.cmd_keep_awake(types.SimpleNamespace(
                duration=5, label="unreach", json=True))
    finally:
        mod.connect = old_connect
        mod.run_plink_raw = old_raw
        mod.emit = old_emit
        sys.stdout = old_stdout
    unreach_res = json.loads(buf.getvalue())
    check("cmd_keep_awake unreachable device fails without input",
          rc_unreach == 1 and unreach_res.get("ok") is False
          and "unreachable" in (unreach_res.get("error") or ""),
          (rc_unreach, unreach_res))
    mod.connect = old_connect
    mod.emit = lambda result, as_json: None
    old_called = {"n": 0}
    mod.connect = lambda: (old_called.__setitem__("n", old_called["n"] + 1) or {"host": "x"}, True)
    try:
        rc_bad = mod.cmd_keep_awake(types.SimpleNamespace(duration=0, label="bad", json=True))
    finally:
        mod.connect = old_connect
        mod.run_plink_raw = old_raw
        mod.emit = old_emit
    check("cmd_keep_awake invalid duration exits 2 before connect",
          rc_bad == 2 and old_called["n"] == 0, (rc_bad, old_called))
    # KeyboardInterrupt (Ctrl-C) and SIGTERM handler path fails closed with 130.
    mod.connect = lambda: ({"host": "192.168.123.108"}, True)
    def fake_ka_interrupt(*a, **kw):
        raise KeyboardInterrupt()
    mod.run_plink_raw = fake_ka_interrupt
    mod.emit = lambda result, as_json: print(json.dumps(result))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc_int = mod.cmd_keep_awake(types.SimpleNamespace(
                duration=5, label="unit-ka-int", json=True))
    finally:
        mod.connect = old_connect
        mod.run_plink_raw = old_raw
        mod.emit = old_emit
        sys.stdout = old_stdout
    int_res = json.loads(buf.getvalue())
    check("cmd_keep_awake interrupt fails closed with exit 130 and unconfirmed remote cleanup",
          rc_int == 130 and int_res.get("ok") is False
          and int_res.get("local_ssh_terminated") is True
          and int_res.get("remote_cleanup_confirmed") is False
          and "not confirmed" in (int_res.get("error") or ""),
          (rc_int, int_res))

    # Process-level SIGINT/SIGTERM tests: actual q10ctl child starts a fake
    # plink long-running child; the signal must make q10ctl exit 130 and
    # terminate that child (simulating closing the SSH session).
    with tempfile.TemporaryDirectory(prefix="q10ctl-ka-sig-") as td:
        td = Path(td)
        fake_plink = td / "fake_plink.py"
        fake_plink.write_text(
            "#!/usr/bin/env python3\n"
            "import os, sys, time\n"
            "last = sys.argv[-1] if len(sys.argv) > 1 else ''\n"
            "if 'Q10CTL_PROBE_OK' in last:\n"
            "    print('Q10CTL_PROBE_OK')\n"
            "    print('UNIT-HOST')\n"
            "    sys.exit(0)\n"
            "open(os.environ['Q10CTL_TEST_PIDFILE'], 'w').write(str(os.getpid()))\n"
            "time.sleep(60)\n",
            encoding="utf-8")
        fake_plink.chmod(0o755)
        for sig, sig_name in ((signal.SIGINT, "SIGINT"), (signal.SIGTERM, "SIGTERM")):
            pidfile = td / ("pid-" + sig_name.lower())
            env = dict(os.environ)
            env["PLINK"] = str(fake_plink)
            env["Q10CTL_TEST_PIDFILE"] = str(pidfile)
            host_proc = subprocess.Popen(
                [sys.executable, str(Q10CTL_PATH), "keep-awake",
                 "--duration", "60", "--label", "unit-sig-" + sig_name.lower(),
                 "--json"],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
            fake_pid = None
            deadline = time.monotonic() + 8.0
            while time.monotonic() < deadline:
                if pidfile.is_file() and pidfile.read_text().strip().isdigit():
                    fake_pid = int(pidfile.read_text().strip())
                    break
                if host_proc.poll() is not None:
                    break
                time.sleep(0.05)
            if fake_pid is None:
                out_sig, err_sig = host_proc.communicate(timeout=5)
                check("keep-awake %s signal child setup" % sig_name, False,
                      (host_proc.returncode, out_sig, err_sig))
                continue
            host_proc.send_signal(sig)
            out_sig, err_sig = host_proc.communicate(timeout=10)
            child_alive = True
            child_deadline = time.monotonic() + 4.0
            while time.monotonic() < child_deadline:
                try:
                    os.kill(fake_pid, 0)
                except ProcessLookupError:
                    child_alive = False
                    break
                time.sleep(0.05)
            if child_alive:
                try:
                    os.kill(fake_pid, signal.SIGKILL)
                except Exception:
                    pass
            try:
                sig_res = json.loads(out_sig)
            except Exception:
                sig_res = {}
            check("keep-awake %s process-level exits 130 and terminates SSH child" % sig_name,
                  host_proc.returncode == 130
                  and not child_alive
                  and sig_res.get("ok") is False
                  and sig_res.get("local_ssh_terminated") is True
                  and sig_res.get("remote_cleanup_confirmed") is False,
                  (host_proc.returncode, child_alive, out_sig, err_sig))

    # ------------------------------------------------------------------
    # q10ctl 1.9: session, background keep-awake, device state and live metrics
    # ------------------------------------------------------------------
    check("q10ctl version is 1.10", mod.TOOL_VERSION == "1.10", mod.TOOL_VERSION)
    check("QNX CPU time parser handles seconds/m/s/hms forms",
          mod._parse_qnx_cpu_seconds("5.868") == 5.868
          and abs(mod._parse_qnx_cpu_seconds("2m07s") - 127.0) < 1e-6
          and abs(mod._parse_qnx_cpu_seconds("1h02m03s") - 3723.0) < 1e-6
          and mod._parse_qnx_cpu_seconds("bad") is None
          and mod._parse_qnx_cpu_seconds(None) is None)
    check("QNX vmstat size parser handles hex pages",
          mod._parse_qnx_size_bytes("0x27a0") == 0x27a0 * 4096
          and mod._parse_qnx_size_bytes("0x100") == 0x100 * 4096
          and mod._parse_qnx_size_bytes("x") is None)

    # Read-only device state query parse + failure.
    old_raw = mod.run_plink_raw
    def fake_devstate(host, cmd, stdin_bytes=None, timeout=None, stdout_path=None):
        return 0, (b"Q10CTL_DEVSTATE_BEGIN\nDEVICE_UTC=2026-12-26T14:00:00Z\n"
                   b"NAV_LOCKED=notLocked\nNAV_PAGE=Main\nNAV_IDLE=idle\n"
                   b"MEM_TOTAL_KB=2097152\nMEM_FREE_KB=1000000\n"
                   b"Q10CTL_DEVSTATE_END\n"), ""
    try:
        mod.run_plink_raw = fake_devstate
        ds = mod.read_device_state("192.168.123.108")
    finally:
        mod.run_plink_raw = old_raw
    check("read_device_state parses navigator/memory fields",
          ds.get("ok") is True and ds.get("is_device_locked") == "notLocked"
          and ds.get("e_page") == "Main" and ds.get("idle_mode") == "idle"
          and ds.get("mem_total_kb") == 2097152
          and ds.get("mem_free_kb") == 1000000, ds)
    mod.run_plink_raw = lambda *a, **k: (1, b"", "fail")
    try:
        ds_bad = mod.read_device_state("192.168.123.108")
    finally:
        mod.run_plink_raw = old_raw
    check("read_device_state fails closed on SSH error",
          ds_bad.get("ok") is False and bool(ds_bad.get("error")), ds_bad)

    # Query script itself executes against fake libscreen and reports value.
    qcode, qmeta, qstate = run_keep_awake_query_script_fake(
        mod.KEEP_AWAKE_QUERY_SCRIPT, keep_awakes=1)
    check("keep-awake query helper reads display 82 and destroys context",
          qcode == 0 and qmeta.get("ok") is True
          and qmeta.get("keep_awakes") == 1
          and qmeta.get("context_created") is True
          and qmeta.get("context_destroyed") is True
          and qstate["props"] == [82] and qstate["destroyed"] == 1,
          (qcode, qmeta, qstate))
    qcode_bad, qmeta_bad, _ = run_keep_awake_query_script_fake(
        mod.KEEP_AWAKE_QUERY_SCRIPT, keep_awakes=1, prop_rc=-1)
    check("keep-awake query helper fails closed on property read failure",
          qcode_bad == 1 and qmeta_bad.get("ok") is False
          and "KEEP_AWAKES" in (qmeta_bad.get("error") or ""),
          (qcode_bad, qmeta_bad))
    qcode_d, qmeta_d, _ = run_keep_awake_query_script_fake(
        mod.KEEP_AWAKE_QUERY_SCRIPT, keep_awakes=0, destroy_rc=-1)
    check("keep-awake query helper fails closed on context destroy failure",
          qcode_d == 1 and qmeta_d.get("ok") is False
          and qmeta_d.get("context_destroyed") is False,
          (qcode_d, qmeta_d))

    # Query host paths / cleanup verification cases.
    def fake_query_resp(obj_text):
        return lambda host, cmd, stdin_bytes=None, timeout=None, stdout_path=None: (
            0, b"Q10CTL_KEEP_AWAKE_QUERY=" + obj_text.encode() + b"\n", "")
    mod.run_plink_raw = fake_query_resp(json.dumps({
        "ok": True, "keep_awakes": 0, "context_created": True,
        "context_destroyed": True}))
    try:
        q = mod.query_keep_awakes("192.168.123.108")
    finally:
        mod.run_plink_raw = old_raw
    check("query_keep_awakes parses independent query response",
          q.get("ok") is True and q.get("keep_awakes") == 0, q)
    mod.run_plink_raw = fake_query_resp(json.dumps({"ok": False, "error": "x"}))
    try:
        q_bad = mod.query_keep_awakes("192.168.123.108")
    finally:
        mod.run_plink_raw = old_raw
    check("query_keep_awakes fails closed on helper failure",
          q_bad.get("ok") is False, q_bad)

    ready_v = {"ok": True, "pid": 4321, "keep_awakes_before": 0,
               "keep_awakes_after": 1, "window_created": True,
               "context_created": True}
    done_v = {"ok": True, "pid": 4321, "keep_awakes_before": 0,
              "keep_awakes_after": 1, "window_destroyed": True,
              "context_destroyed": True, "cleanup_baseline_confirmed": True,
              "keep_awakes_after_cleanup": 0, "stop_reason": "signal"}
    def with_cleanup_mocks(query_obj, proc_obj, fn):
        old_q, old_p = mod.query_keep_awakes, mod.query_helper_process
        mod.query_keep_awakes = lambda host: dict(query_obj)
        mod.query_helper_process = lambda host, pid: dict(proc_obj)
        try:
            return fn()
        finally:
            mod.query_keep_awakes, mod.query_helper_process = old_q, old_p
    v_ok = with_cleanup_mocks(
        {"ok": True, "keep_awakes": 0},
        {"ok": True, "pid": 4321, "present": False},
        lambda: mod.verify_keep_awake_cleanup("192.168.123.108", ready_v, done_v))
    check("cleanup verification passes strict baseline + process gone",
          v_ok.get("ok") is True and v_ok.get("baseline") == 0, v_ok)
    v_stale = with_cleanup_mocks(
        {"ok": True, "keep_awakes": 1},
        {"ok": True, "pid": 4321, "present": False},
        lambda: mod.verify_keep_awake_cleanup("192.168.123.108", ready_v, done_v))
    check("cleanup verification fails when independent KEEP_AWAKES stale",
          v_stale.get("ok") is False
          and v_stale["checks"]["independent_baseline_match"] is False, v_stale)
    v_proc = with_cleanup_mocks(
        {"ok": True, "keep_awakes": 0},
        {"ok": True, "pid": 4321, "present": True},
        lambda: mod.verify_keep_awake_cleanup("192.168.123.108", ready_v, done_v))
    check("cleanup verification fails when helper process remains",
          v_proc.get("ok") is False
          and v_proc["checks"]["helper_process_gone"] is False, v_proc)
    v_done_bad = with_cleanup_mocks(
        {"ok": True, "keep_awakes": 0},
        {"ok": True, "pid": 4321, "present": False},
        lambda: mod.verify_keep_awake_cleanup(
            "192.168.123.108", ready_v,
            dict(done_v, cleanup_baseline_confirmed=False)))
    check("cleanup verification fails when helper DONE unconfirmed",
          v_done_bad.get("ok") is False
          and v_done_bad["checks"]["cleanup_baseline_confirmed"] is False,
          v_done_bad)

    # Live probe additions: script includes device/process fields and parser
    # extracts them into poll records.
    live_script = mod.build_live_probe_script(mod.PROFILE, 0, "", "abcdef0123456789")
    check("live probe script includes navigator and RetroArch metric queries",
          "NAV_LOCKED" in live_script and "NAV_PAGE" in live_script
          and "MEM_TOTAL_KB" in live_script and "RA_CPU" in live_script
          and "map_phys" in live_script and "RA_$_key" in live_script)
    live_fields = base_fields(cur["log_dir"] + "/retroarch-20261226-140000-1234.log",
                              10, 0, b"", changed=1)
    live_fields.update({
        "NAV_LOCKED": "notLocked", "NAV_PAGE": "Main", "NAV_IDLE": "idle",
        "MEM_TOTAL_KB": "2097152", "MEM_FREE_KB": "1000000",
        "RA_PID": "1234", "RA_CPU": "2m07s|5.868",
        "RA_map_size": "0x606c", "RA_map_phys": "0x27a0",
        "RA_rss_wired": "0x29a",
    })
    parsed_live = mod.parse_live_output(
        make_live_bytes(nonce, live_fields, b""), nonce)
    check("live parser extracts device state and process CPU/memory metrics",
          parsed_live["device_state"].get("is_device_locked") == "notLocked"
          and parsed_live["device_state"].get("mem_free_kb") == 1000000
          and parsed_live["process_metrics"].get("pid") == 1234
          and abs(parsed_live["process_metrics"].get("cpu_user_s") - 127.0) < 1e-6
          and abs(parsed_live["process_metrics"].get("cpu_sys_s") - 5.868) < 1e-6
          and parsed_live["process_metrics"].get("map_phys_bytes") == 0x27a0 * 4096,
          (parsed_live.get("device_state"), parsed_live.get("process_metrics")))
    live_st = mod.new_live_state("run-metrics")
    rec_m, ev_m = mod.update_live_state(live_st, {
        "procs": [{"pid": 1234, "name": "RetroArch"}],
        "log_path": live_fields["LOG_PATH"],
        "log_name": os.path.basename(live_fields["LOG_PATH"]),
        "log_size": 10, "log_mtime": "1", "log_first_cksum": "a 256",
        "log_changed": 1, "data_offset": 0, "data_len": 0, "data_skipped": 0,
        "data": b"", "bytes_received": 100,
        "device_state": parsed_live["device_state"],
        "process_metrics": parsed_live["process_metrics"],
    }, "run-metrics", 0, "2026-12-26T14:00:00Z")
    check("live poll record carries device/process metrics and epoch",
          rec_m.get("device_state", {}).get("e_page") == "Main"
          and rec_m.get("process_metrics", {}).get("pid") == 1234
          and isinstance(rec_m.get("collected_epoch"), float), rec_m)
    check("live filter recognizes nano_j2me prof lines as performance",
          mod.classify_live_line(
              "RetroArch [INFO] :: [nano_j2me] prof t=2000ms phase=RUN dt=2000ms") == "performance")

    # Process-level fake plink used by session/background tests.
    with tempfile.TemporaryDirectory(prefix="q10ctl-v19-") as td:
        td = Path(td)
        fake_plink = td / "fake_plink.py"
        fake_plink.write_text(FAKE_Q10_PLINK_SCRIPT, encoding="utf-8")
        fake_plink.chmod(0o755)
        base_env = dict(os.environ)
        base_env["PLINK"] = str(fake_plink)

        # Background keep-awake: start -> status -> stop -> cleanup verified.
        env_bg = dict(base_env)
        env_bg["Q10CTL_FAKE_PLINK_LOG"] = str(td / "bg-plink.log")
        env_bg["Q10CTL_FAKE_HELPER_PIDFILE"] = str(td / "bg-helper.pid")
        old_runs = mod.__dict__.get("TEST_RUNS_DIR")
        bg_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "keep-awake", "--background",
             "--duration", "10", "--label", "bg-unit", "--json"],
            capture_output=True, text=True, env=env_bg, timeout=30)
        try:
            bg_res = json.loads(bg_proc.stdout)
        except Exception:
            bg_res = {}
        check("keep-awake --background starts detached supervisor and returns active",
              bg_proc.returncode == 0 and bg_res.get("ok") is True
              and bg_res.get("kind") == "keep-awake-background"
              and bg_res.get("state") == "active"
              and bg_res.get("ready", {}).get("keep_awakes_after") == 1
              and Path(bg_res.get("state_file", "/nonexistent")).is_file(),
              (bg_proc.returncode, bg_res, bg_proc.stderr[-500:]))
        bg_run_id = bg_res.get("run_id")
        bg_run_dir = Path(bg_res.get("run_dir", "/nonexistent"))
        st_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "keep-awake", "--status",
             "--run-id", str(bg_run_id), "--json"],
            capture_output=True, text=True, env=env_bg, timeout=15)
        try:
            st_res = json.loads(st_proc.stdout)
        except Exception:
            st_res = {}
        check("keep-awake --status reports active background supervisor",
              st_proc.returncode == 0 and st_res.get("ok") is True
              and st_res.get("state") == "active"
              and st_res.get("supervisor_alive") is True, (st_proc.returncode, st_res))
        stop_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "keep-awake", "--stop",
             "--run-id", str(bg_run_id), "--json"],
            capture_output=True, text=True, env=env_bg, timeout=35)
        try:
            stop_res = json.loads(stop_proc.stdout)
        except Exception:
            stop_res = {}
        check("keep-awake --stop gracefully terminates helper and confirms cleanup",
              stop_proc.returncode == 0 and stop_res.get("ok") is True
              and stop_res.get("state") == "stopped"
              and stop_res.get("cleanup_confirmed") is True
              and stop_res.get("done", {}).get("cleanup_baseline_confirmed") is True
              and (bg_run_dir / "keep-awake-done.json").is_file()
              and (bg_run_dir / "SHA256SUMS").is_file(),
              (stop_proc.returncode, stop_res, stop_proc.stderr[-500:]))
        status_after = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "keep-awake", "--status", "--json"],
            capture_output=True, text=True, env=env_bg, timeout=15)
        try:
            sa_res = json.loads(status_after.stdout)
        except Exception:
            sa_res = {}
        check("keep-awake --status lists no active runs after stop",
              status_after.returncode == 0 and sa_res.get("ok") is True
              and sa_res.get("active_count") == 0
              and any(r.get("run_id") == bg_run_id
                      and r.get("state") == "stopped"
                      for r in sa_res.get("runs") or []), sa_res)

        # Background cleanup failure must fail closed and report state failed.
        env_bg_bad = dict(base_env)
        env_bg_bad["Q10CTL_FAKE_CLEANUP_BAD"] = "1"
        bad_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "keep-awake", "--background",
             "--duration", "10", "--label", "bg-bad", "--json"],
            capture_output=True, text=True, env=env_bg_bad, timeout=30)
        try:
            bad_res = json.loads(bad_proc.stdout)
        except Exception:
            bad_res = {}
        # helper still becomes active; stop should fail closed on bad cleanup.
        bad_stop = None
        if bad_res.get("ok") and bad_res.get("run_id"):
            bad_stop_proc = subprocess.run(
                [sys.executable, str(Q10CTL_PATH), "keep-awake", "--stop",
                 "--run-id", bad_res["run_id"], "--json"],
                capture_output=True, text=True, env=env_bg_bad, timeout=35)
            try:
                bad_stop = json.loads(bad_stop_proc.stdout)
            except Exception:
                bad_stop = {}
            bad_rc = bad_stop_proc.returncode
        else:
            bad_rc = bad_proc.returncode
        check("keep-awake background bad cleanup fails closed",
              bad_res.get("ok") is True and bad_rc != 0
              and isinstance(bad_stop, dict) and bad_stop.get("ok") is False
              and bad_stop.get("cleanup_confirmed") is False,
              (bad_res, bad_rc, bad_stop))

        # Session: success archives command output, pre/post state, keep-awake
        # lifecycle and cleanup verification; command failure still cleans up.
        env_s = dict(base_env)
        env_s["Q10CTL_FAKE_PLINK_LOG"] = str(td / "session-plink.log")
        env_s["Q10CTL_FAKE_HELPER_PIDFILE"] = str(td / "session-helper.pid")
        child_lock_script = (
            "import importlib.machinery, importlib.util; "
            "loader=importlib.machinery.SourceFileLoader('q10ctl', %r); "
            "spec=importlib.util.spec_from_loader('q10ctl', loader); "
            "mod=importlib.util.module_from_spec(spec); loader.exec_module(mod); "
            "cm=mod.collection_lock('child-command'); cm.__enter__(); "
            "cm.__exit__(None, None, None); print('session-command-ok')"
            % str(Q10CTL_PATH))
        s_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-unit",
             "--duration", "10", "--json", "--",
             sys.executable, "-c", child_lock_script],
            capture_output=True, text=True, env=env_s, timeout=40)
        try:
            s_res = json.loads(s_proc.stdout)
        except Exception:
            s_res = {}
        s_run_dir = Path(s_res.get("run_dir", "/nonexistent"))
        s_meta = (json.loads((s_run_dir / "meta.json").read_text(encoding="utf-8"))
                  if (s_run_dir / "meta.json").is_file() else {})
        check("session wraps host command with keep-awake and archives results",
              s_proc.returncode == 0 and s_res.get("ok") is True
              and s_res.get("kind") == "session"
              and s_res.get("test_rc") == 0
              and s_res.get("keep_awake", {}).get("cleanup_confirmed") is True
              and s_res.get("keep_awake", {}).get("done", {}).get(
                  "cleanup_baseline_confirmed") is True
              and (s_run_dir / "session" / "test.log").read_text(
                  encoding="utf-8").strip() == "session-command-ok"
              and (s_run_dir / "session" / "device-pre.json").is_file()
              and (s_run_dir / "session" / "device-post.json").is_file()
              and (s_run_dir / "session" / "keep-awake-cleanup.json").is_file()
              and (s_run_dir / "SHA256SUMS").is_file()
              and s_meta.get("kind") == "automation-session"
              and s_meta.get("ok") is True
              and s_meta.get("session", {}).get("test_rc") == 0,
              (s_proc.returncode, s_res, s_proc.stderr[-800:]))

        fail_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-fail",
             "--duration", "10", "--json", "--",
             sys.executable, "-c", "import sys; print('will-fail'); sys.exit(3)"],
            capture_output=True, text=True, env=env_s, timeout=40)
        try:
            fail_res = json.loads(fail_proc.stdout)
        except Exception:
            fail_res = {}
        fail_dir = Path(fail_res.get("run_dir", "/nonexistent"))
        fail_meta = (json.loads((fail_dir / "meta.json").read_text(encoding="utf-8"))
                     if (fail_dir / "meta.json").is_file() else {})
        check("session command failure archives failure and still cleans keep-awake",
              fail_proc.returncode == 1 and fail_res.get("ok") is False
              and fail_res.get("test_rc") == 3
              and fail_res.get("keep_awake", {}).get("cleanup_confirmed") is True
              and fail_meta.get("ok") is False
              and (fail_dir / "session" / "test.log").read_text(
                  encoding="utf-8").strip() == "will-fail",
              (fail_proc.returncode, fail_res, fail_proc.stderr[-500:]))

        # Session: keep-awake helper lost early -> command terminated, fail closed.
        env_lost = dict(base_env)
        env_lost["Q10CTL_FAKE_HELPER_EXIT"] = "1"
        lost_pid = td / "lost-child.pid"
        lost_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-lost",
             "--duration", "10", "--json", "--",
             sys.executable, "-c",
             "import os,time; open(%r,'w').write(str(os.getpid())); time.sleep(30)"
             % str(lost_pid)],
            capture_output=True, text=True, env=env_lost, timeout=40)
        try:
            lost_res = json.loads(lost_proc.stdout)
        except Exception:
            lost_res = {}
        lost_alive = False
        if lost_pid.is_file():
            try:
                os.kill(int(lost_pid.read_text()), 0)
                lost_alive = True
            except Exception:
                pass
        check("session fails closed and terminates command if keep-awake exits early",
              lost_proc.returncode == 1 and lost_res.get("ok") is False
              and "keep-awake" in (lost_res.get("error") or "")
              and not lost_alive,
              (lost_proc.returncode, lost_res, lost_proc.stderr[-500:]))

        # Session timeout: kills command, cleans keep-awake, exit 124.
        to_pid = td / "timeout-child.pid"
        to_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-timeout",
             "--duration", "1", "--json", "--",
             sys.executable, "-c",
             "import os,time; open(%r,'w').write(str(os.getpid())); time.sleep(30)"
             % str(to_pid)],
            capture_output=True, text=True, env=env_s, timeout=40)
        try:
            to_res = json.loads(to_proc.stdout)
        except Exception:
            to_res = {}
        to_alive = False
        if to_pid.is_file():
            try:
                os.kill(int(to_pid.read_text()), 0)
                to_alive = True
            except Exception:
                pass
        check("session timeout exits 124, stops command and cleans keep-awake",
              to_proc.returncode == 124 and to_res.get("ok") is False
              and to_res.get("timeout") is True
              and to_res.get("test_rc") is not None
              and to_res.get("keep_awake", {}).get("cleanup_confirmed") is True
              and not to_alive,
              (to_proc.returncode, to_res, to_proc.stderr[-500:]))

        # Session SIGINT: kills command, cleans keep-awake, exits 130.
        int_pid = td / "int-child.pid"
        int_proc = subprocess.Popen(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-int",
             "--duration", "20", "--json", "--",
             sys.executable, "-c",
             "import os,time; open(%r,'w').write(str(os.getpid())); time.sleep(30)"
             % str(int_pid)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env_s)
        deadline = time.monotonic() + 12.0
        while time.monotonic() < deadline and not int_pid.is_file():
            if int_proc.poll() is not None:
                break
            time.sleep(0.05)
        time.sleep(0.2)
        int_proc.send_signal(signal.SIGINT)
        int_out, int_err = int_proc.communicate(timeout=40)
        try:
            int_res = json.loads(int_out)
        except Exception:
            int_res = {}
        int_alive = False
        if int_pid.is_file():
            try:
                os.kill(int(int_pid.read_text()), 0)
                int_alive = True
            except Exception:
                pass
        check("session SIGINT exits 130, stops command and cleans keep-awake",
              int_proc.returncode == 130 and int_res.get("ok") is False
              and int_res.get("interrupted") is True
              and int_res.get("interrupted_signal") == int(signal.SIGINT)
              and int_res.get("keep_awake", {}).get("cleanup_confirmed") is True
              and not int_alive,
              (int_proc.returncode, int_res, int_err[-500:]))

        # Session SIGTERM follows the same interrupt cleanup path.
        term_pid = td / "term-child.pid"
        term_proc = subprocess.Popen(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-term",
             "--duration", "20", "--json", "--",
             sys.executable, "-c",
             "import os,time; open(%r,'w').write(str(os.getpid())); time.sleep(30)"
             % str(term_pid)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env_s)
        deadline = time.monotonic() + 12.0
        while time.monotonic() < deadline and not term_pid.is_file():
            if term_proc.poll() is not None:
                break
            time.sleep(0.05)
        time.sleep(0.2)
        term_proc.send_signal(signal.SIGTERM)
        term_out, term_err = term_proc.communicate(timeout=40)
        try:
            term_res = json.loads(term_out)
        except Exception:
            term_res = {}
        term_alive = False
        if term_pid.is_file():
            try:
                os.kill(int(term_pid.read_text()), 0)
                term_alive = True
            except Exception:
                pass
        check("session SIGTERM exits 130, stops command and cleans keep-awake",
              term_proc.returncode == 130 and term_res.get("ok") is False
              and term_res.get("interrupted") is True
              and term_res.get("interrupted_signal") == int(signal.SIGTERM)
              and term_res.get("keep_awake", {}).get("cleanup_confirmed") is True
              and not term_alive,
              (term_proc.returncode, term_res, term_err[-500:]))

        # Session with live polling archives poll records with new metrics.
        env_p = dict(base_env)
        env_p["Q10CTL_FAKE_PLINK_LOG"] = str(td / "session-poll-plink.log")
        poll_proc = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-poll",
             "--duration", "10", "--poll-interval", "2", "--json", "--",
             sys.executable, "-c", "import time; time.sleep(2.4)"],
            capture_output=True, text=True, env=env_p, timeout=40)
        try:
            poll_res = json.loads(poll_proc.stdout)
        except Exception:
            poll_res = {}
        poll_dir = Path(poll_res.get("run_dir", "/nonexistent"))
        poll_recs = []
        polls_file = poll_dir / "live" / "live-polls.jsonl"
        if polls_file.is_file():
            poll_recs = [json.loads(line) for line in
                         polls_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        check("session --poll-interval archives live metrics alongside command",
              poll_proc.returncode == 0 and poll_res.get("ok") is True
              and poll_res.get("live", {}).get("polls", 0) >= 1
              and any(r.get("process_metrics", {}) and
                      r.get("process_metrics", {}).get("pid") == 1234
                      for r in poll_recs),
              (poll_proc.returncode, poll_res, poll_proc.stderr[-500:]))

        # Session cleanup verification failure fails closed.
        env_q = dict(base_env)
        env_q["Q10CTL_FAKE_QUERY_STALE"] = "1"
        bad_sess = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "sess-stale",
             "--duration", "10", "--json", "--", sys.executable, "-c", "pass"],
            capture_output=True, text=True, env=env_q, timeout=40)
        try:
            bad_sess_res = json.loads(bad_sess.stdout)
        except Exception:
            bad_sess_res = {}
        check("session fails closed when independent cleanup baseline is stale",
              bad_sess.returncode == 1 and bad_sess_res.get("ok") is False
              and bad_sess_res.get("keep_awake", {}).get("cleanup_confirmed") is False,
              (bad_sess.returncode, bad_sess_res, bad_sess.stderr[-500:]))

        # Invalid args rejected before device operations.
        bad_args = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--duration", "0", "--",
             sys.executable, "-c", "pass"], capture_output=True, text=True,
            env=base_env, timeout=15)
        no_cmd = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--label", "x"],
            capture_output=True, text=True, env=base_env, timeout=15)
        bad_poll = subprocess.run(
            [sys.executable, str(Q10CTL_PATH), "session", "--poll-interval", "1",
             "--", sys.executable, "-c", "pass"], capture_output=True, text=True,
            env=base_env, timeout=15)
        check("session invalid args exit 2 without device work",
              bad_args.returncode == 2 and no_cmd.returncode == 2
              and bad_poll.returncode == 2,
              (bad_args.returncode, no_cmd.returncode, bad_poll.returncode))

        # cleanup lock stays released after session runs
        try:
            # background run dirs were archived under the temp? They used the
            # real TEST_RUNS_DIR (ignored out/logs/test-runs); verify lock file
            # only via an in-process lock check with an isolated test-runs root.
            old_test_runs = mod.TEST_RUNS_DIR
            with tempfile.TemporaryDirectory(prefix="q10ctl-lock-") as lock_td:
                mod.TEST_RUNS_DIR = Path(lock_td) / "runs"
                with mod.collection_lock("unit-after-session"):
                    pass
            mod.TEST_RUNS_DIR = old_test_runs
            lock_ok = True
        except Exception:
            lock_ok = False
        check("collection lock usable after session tests", lock_ok)

    print("Q10CTL_TESTS: %d passed, %d failed" % (PASS, FAIL))
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
