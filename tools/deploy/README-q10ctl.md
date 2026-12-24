# q10ctl — Phase 1 capture controller (Q10 / RetroArch)

> **Q10 真机操作前强制阅读**：[`docs/operations/Q10-DEVICE-OPERATIONS.md`](../../docs/operations/Q10-DEVICE-OPERATIONS.md)。本工具只读、不支持 launch/输入注入/可靠截图；`capture` 的截图 `blocked`/exit 3 是预期结果，不得循环重试。当前默认 profile 为 `retroarch-1.3.6.3`（`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`）；旧 1.0.2 仅保留为明确命名的非默认 legacy reference，不是当前默认，也不能通过环境变量选择。

Read-only test-rig controller for the BlackBerry Q10 RetroArch + MRP setup.
Phase 1 implements only three host commands:

```
q10ctl status --json
q10ctl capture --label <label> [--no-screenshot] [--json]
q10ctl collect-logs [--label <label>] [--json]
```

Everything else (core dumps, bundles, input injection, game launch, GUI
automation, audio judgement, libscreen capture) is deliberately absent.
It also does not read `content_history.lpl` and cannot retrieve the recent
games list. No input/launch/permission automation exists in this tool.
No device write or device temporary directory is created.

## Requirements

- Python 3 (standard library only)
- PuTTY `plink` and `pscp` on `PATH`
- SSH key `q10-root/keys/id_rsa.ppk`
- Device reachable on one of, in this order:
  1. `192.168.123.108`
  2. `169.254.0.1`
  3. `100.74.248.99`

The host key is pinned to
`SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU` and passed to every
`plink`/`pscp` call via `-hostkey` together with `-batch`. It cannot be
overridden, checking is never disabled, and an unknown/mismatched key fails
the run. Address probing switches address only; no network configuration is
touched.

Only three external overrides are supported: `PLINK`, `PSCP`, and
`Q10_MAX_LOG_BYTES`. SSH user (`root`), key path, host key, fixed address
order, profile identity and paths are fixed constants and cannot be overridden
by environment variables.

## Current 1.3.6.3 profile (default)

- Package-Name: `com.RetroArch`
- Package-Id: `gYABgCVlRf6IPt9rEjoC-3ISxas`
- Full application ID: `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
- Version: `1.3.6.3`
- App dir: `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
- Cores: `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/cores/vmrp_libretro_qnx.so`
- Config: `/accounts/1000/shared/misc/retroarch/retroarch.cfg`
- Log directory: `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs`

Expected core identity is computed offline from the repository artifact
`artifacts/cores/vmrp_libretro_qnx.so` (current tracked artifact cksum/size
`2095846700 / 307122`). If that local artifact is unavailable, `status`
reports `core` as `unverified` (`match: null`) rather than a false match or an
old 1.0.2 checksum.

Device log selection is read-only: the probe checks only the profile log
directory for the fixed historical name `log` and current-format
`retroarch-YYYYMMDD-HHMMSS-PID.log` files. Current-format files are preferred
by timestamp/PID/collision-suffix numeric order; the historical fixed name is
accepted only as a fallback when no timestamped log exists. Paths outside the
profile log directory are rejected. If no candidate exists, `logs` is
reported missing and `collect-logs` fails closed instead of guessing a path.
Real-device log filename/existence is **NOT_TESTED** in this offline
maintenance pass.

`Q10_MAX_LOG_BYTES` must be a non-negative integer (default `33554432`);
`0` explicitly disables trimming. Invalid or negative values fail closed with
a clear error.

## Usage

```sh
cd /path/to/01_BB10   # repository root

# 1A: device/runtime state as JSON (only under explicit task authorization)
./tools/deploy/q10ctl status --json

# 1E: archive the current log into a fresh run directory
./tools/deploy/q10ctl collect-logs --label 1e-after-1a

# 1B/1C/1D: archive a labelled moment. Screenshot is blocked in Phase 1:
# no safe screenshot tool exists, so capture records the blocker and exits 3,
# while still archiving meta.json, logs/log and SHA256SUMS.
# Do not loop or batch retry capture waiting for a screenshot.
# The three commands below are independent manual-moment examples, not a
# script to run in sequence/batch.
./tools/deploy/q10ctl capture --label 1b-qml-main
./tools/deploy/q10ctl capture --label 1c-tab-switched
./tools/deploy/q10ctl capture --label 1d-game-running

# Logs-only snapshot with exit 0 (no screenshot attempt)
./tools/deploy/q10ctl capture --label manual-check --no-screenshot
```

`status` is human-readable without `--json`. `capture` and `collect-logs`
print a summary unless `--json` is given.

Exit codes: `0` success, `1` unreachable/transport failure, `2` usage,
`3` capture done but screenshot blocked.

## What `status` reports

- `profile`: current profile name, Package-Name/Package-Id, full app ID, version
- `connection`: successful host, pinned host key, per-address attempts
- `core`: path, exists, device cksum/size, expected cksum/size/source, `match`
  (or `null` when local expected artifact is unavailable), check `unverified`
- `config`: path, exists, digest (`cksum` on this firmware because the device
  has no `sha256sum`), size, `menu_keys` (menu toggle key/btn/axis, menu driver,
  fullscreen; repeated keys are counted under `_repeat_counts`)
- `logs`: directory, dir existence, selected path, candidate count, cksum, size
- `retroarch`: running flag, pid, process name, all matching processes
- `checks`: `ssh`, `core`, `config`, `logs`, `retroarch`, `screenshot`
- `screenshot_tool`: blocker status and the evidence behind it

## Run archive layout

Each run gets a unique `run_id` (`<UTC timestamp>-<label>-<random>`); existing
runs are never reused or overwritten.

```
out/logs/test-runs/<run_id>/
  meta.json       # run id, label, connection, profile, status, log/screenshot info
  logs/log        # copy of the selected device log, original untouched
  SHA256SUMS      # host-computed hashes of every other file
  screen-000.png  # only if a safe screenshot tool exists (not in Phase 1)
```

`test-runs/` is kept out of git by a generated `test-runs/.gitignore`
containing `*`. `build-cycle.sh` does not pick a global "latest" directory: it
passes a unique cycle label, reads the JSON result, and validates the returned
`run_dir` and `meta.json` against that label/run_id/root before using it.

## Safety constraints

- Device writes: **none** in Phase 1. The status/config/log probe is read-only
  (streamed over SSH stdin as `sh -s`); `pscp` only reads the selected log.
- Read-only device operations: `uname`, `cksum`, `grep`, `pidin ar`, `test`,
  `awk` (and `sha256sum` only if present; no `ls`/`sed` write operations).
- Never moved/deleted/modified: original logs, core dumps, appdata,
  `retroarch.cfg`, core `.so`, game files.
- No kill, reboot, launch, input injection, GUI automation, automatic
  RetroArch operation, or device temporary directory writes.
- Host hashes (`SHA256SUMS`, `logs.sha256`) are computed after the pull.

## Screenshot discovery (Phase 1 blocker)

Inspected with `snapshot -h`, `snapshot --help`, execution, and host-side
`strings` on copies pulled read-only:

- `/base/usr/bin/snapshot` is a QNX OpenGL ES **demo**, not a screenshot tool.
  Its usage is `usage: snapshot [options]` with only `-size=[w]x[h]` and
  `-format=[str]`; it opens a window, prints
  `<n> frames in <s> seconds = <fps> FPS`, and has no output-file option.
- `/base/bin/screencapture` is the running system screenshot **service**
  (`-U ... -vvvv`), driven over PPS by the screenshot gesture. It saves
  through `camera_roll_set_path`, not to a caller-supplied path.
- `/sbin/screen -h` returns `bad command line`; it is the QNX screen service
  client, not a capture CLI.
- `libscreen` `screen_read_display` capture is explicitly Phase 1.5 scope.

Therefore `capture` does not execute any screenshot command. It records
`screenshot.status = "blocked"` with this evidence and exits 3, while still
archiving logs. A failed screenshot is an accepted Phase 1 result.

## Phase 1 status

- **1A / 1E**: implemented; the current 1.3.6.3 profile and log discovery have
  offline tests in `test-q10ctl.py` / `selfcheck.sh`; Q10 device validation for
  the current profile is **NOT_TESTED** in this maintenance pass.
- **1B/1C/1D**: no screenshot possible in Phase 1 (blocker above).
  The commands exist so a user/parent can archive logs at the right manual
  moment; no attempt is made to drive the UI. Do not mark 1C/1D passed without
  a real screenshot captured at that moment.

## Not implemented (by design)

`collect-coredump`, `bundle`, input injection, game launch, automatic
RetroArch operation, audio judgement, libscreen capture. No MRP source,
build, RetroArch config, device appdata, or core files are modified by this
tool.
