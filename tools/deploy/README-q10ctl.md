# q10ctl — Phase 1 capture controller (Q10 / MRP)

Read-only test-rig controller for the BlackBerry Q10 RetroArch + MRP setup.
Phase 1 implements only three host commands:

```
q10ctl status --json
q10ctl capture --label <label> [--no-screenshot] [--json]
q10ctl collect-logs [--label <label>] [--json]
```

Everything else (core dumps, bundles, input injection, game launch, GUI
automation, audio judgement, libscreen capture) is deliberately absent.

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

## Usage

```sh
cd bb10-mrp

# 1A: device/runtime state as JSON
./tools/q10ctl status --json

# 1E: archive the current log into a fresh run directory
./tools/q10ctl collect-logs --label 1e-after-1a

# 1B/1C/1D: archive a labelled moment. Capture attempts a screenshot first;
# because no safe screenshot tool exists in Phase 1 it records the blocker
# and exits 3, but still archives meta.json, logs/log and SHA256SUMS.
./tools/q10ctl capture --label 1b-qml-main
./tools/q10ctl capture --label 1c-tab-switched
./tools/q10ctl capture --label 1d-game-running

# Logs-only snapshot with exit 0 (no screenshot attempt)
./tools/q10ctl capture --label manual-check --no-screenshot
```

`status` is human-readable without `--json`. `capture` and `collect-logs`
print a summary unless `--json` is given.

Exit codes: `0` success, `1` unreachable/transport failure, `2` usage,
`3` capture done but screenshot blocked.

## What `status` reports

- `connection`: successful host, pinned host key, per-address attempts
- `core`: path, cksum, size, expected `2536367622 / 300204`, `match`
- `config`: path, digest (`cksum` on this firmware because the device has no
  `sha256sum`), size, `menu_keys` (menu toggle key/btn/axis, menu driver,
  fullscreen; repeated keys are counted under `_repeat_counts`)
- `logs`: path, cksum, size
- `retroarch`: running flag, pid, process name, all matching processes
- `checks`: `ssh`, `core`, `config`, `retroarch`, `screenshot`
- `screenshot_tool`: blocker status and the evidence behind it

## Run archive layout

Each run gets a unique `run_id` (`<UTC timestamp>-<label>-<random>`); existing
runs are never reused or overwritten.

```
bb10-mrp/test-runs/<run_id>/
  meta.json       # run id, label, connection, full status, log/screenshot info
  logs/log        # copy of the device log, original untouched
  SHA256SUMS      # host-computed hashes of every other file
  screen-000.png  # only if a safe screenshot tool exists (not in Phase 1)
```

`test-runs/` is kept out of git by a generated `test-runs/.gitignore`
containing `*`.

## Safety constraints

- Device writes: **none** in Phase 1. The status probe is streamed over SSH
  stdin (`plink ... "sh -s"`), so not even a helper file is uploaded.
  `/tmp/q10_capture` remains reserved for future capture work.
- Read-only device operations: `uname`, `cksum`, `grep`, `pidin ar`, `ls`,
  `awk`/`sed`. `pscp` only reads `logs/log`.
- Never moved/deleted/modified: original logs, core dumps, appdata,
  `retroarch.cfg`, core `.so`, game files.
- No kill, reboot, launch, input injection, GUI automation, or automatic
  RetroArch operation.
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
  through `camera_roll_set_path`, not to a caller-supplied path, so it would
  write outside `/tmp/q10_capture`.
- `/sbin/screen -h` returns `bad command line`; it is the QNX screen service
  client, not a capture CLI.
- `libscreen` `screen_read_display` capture is explicitly Phase 1.5 scope.

Therefore `capture` does not execute any screenshot command. It records
`screenshot.status = "blocked"` with this evidence and exits 3, while still
archiving logs. A failed screenshot is an accepted Phase 1 result.

## Phase 1 status

- **1A**: implemented and verified against the device (core matched).
- **1B/1C/1D**: no screenshot possible in Phase 1 (blocker above). The
  commands exist so a user/parent can archive logs at the right manual moment;
  no attempt is made to drive the UI. Do not mark 1C/1D passed without a real
  screenshot captured at that moment.
- **1E**: implemented and verified (`logs/log` pulled, `SHA256SUMS` verifies).

## Not implemented (by design)

`collect-coredump`, `bundle`, input injection, game launch, automatic
RetroArch operation, audio judgement, libscreen capture. No MRP source,
build, RetroArch config, device appdata, or core files are modified by this
tool.
