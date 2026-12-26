# q10ctl — Q10 capture, root libscreen screenshot/key probe and runtime performance controller

> **Q10 真机操作前强制阅读**：[`docs/operations/Q10-DEVICE-OPERATIONS.md`](../../docs/operations/Q10-DEVICE-OPERATIONS.md)。设备操作仍需当前任务明确授权；`q10ctl` 不自动启动/停止 RetroArch 或游戏，不做自动 GUI/弹窗处理。`screenshot`/`capture` 使用 root libscreen 只读显示捕获（失败 exit 3，不触发系统 Allow 弹窗）；`key` 仅作显式、非破坏性按键验证/明确操作，不得用于自动化、打开游戏或确认弹窗。当前默认 profile 为 `retroarch-1.3.6.3`（`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`）；旧 1.0.2 仅保留为明确命名的非默认 legacy reference，不是当前默认，也不能通过环境变量选择。

Host-side controller for the BlackBerry Q10 RetroArch + MRP setup.
Commands:

```
q10ctl status [--json]
q10ctl live [--label <label>] [--run-id <id>] [--interval <s>] [--duration <s>] [--json]
q10ctl finalize --run-id <id> --user-confirmed [--compression auto|host|device]
                [--stability-wait <s>] [--json]
q10ctl screenshot --label <label> [--json]
q10ctl key (--key <name> | --combo <name+name...>) [--action tap|down|up]
           [--hold-ms <ms>] [--label <label>] [--json]
q10ctl capture --label <label> [--no-screenshot] [--json]
q10ctl collect-logs [--label <label>] [--json]
```

`status`, `live`, `finalize`, `collect-logs`, `screenshot`, `capture` are
device read-only (no device files, temporary directories, daemon, or writes).
`key` is the only UI-affecting command: explicit root libscreen key injection
with local audit; it never launches apps/games or accepts dialogs. `live` +
`finalize` implement the two-phase runtime performance collection policy:

- **During a test**: RetroArch/core writes the complete log locally on Q10;
  the host performs low-frequency, filtered, incremental live polling only.
- **After the user confirms the test ended**: one final full-log archive is
  fetched (and compressed either by streaming device-side `gzip` over SSH or
  after a host-side one-shot `pscp` transfer), verified, and archived.
- **Screenshots**: `screenshot` and default `capture` use root libscreen
  `screen_read_display` (`SCREEN_DISPLAY_MANAGER_CONTEXT`) to capture the
  primary display to a local `screenshot.png`; the system `screencapture`/PPS
  Allow dialog path is not invoked.
- **Keys**: `key` uses root libscreen `screen_inject_event`
  (`SCREEN_INPUT_PROVIDER_CONTEXT`, `.provider` rw) for explicit `tap`/`down`/
  `up`/combo events and appends a local audit record to
  `out/logs/input-events.jsonl`.

No device daemon, no device temporary directory, no device writes, no game
launch, no RetroArch start/stop, no content_history modification. System
`Allow` dialogs still require manual user confirmation; root libscreen
screenshot/key paths are not a substitute for that workflow.

## Requirements and connection policy

- Python 3 (standard library only)
- PuTTY `plink` and `pscp` on `PATH`
- SSH key `q10-root/keys/id_rsa.ppk` (protected, never copied/logged)
- Fixed address probe order for `q10ctl`:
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
by environment variables. `live`/`finalize` do not add any host/hostkey/key
override.

Other existing repo transport paths (`deploy-136.sh` LAN/USB/Tailscale with its
explicit deployment overrides, `migrate-content-136.sh` explicit host) are not
reimplemented here; per governance, any runtime performance collection through
any supported transport must follow the same two-phase policy: no full-log
transfer/compression during the test, one final verified collection after user
confirmation. This tool validates its own fixed Tailscale/address-list path;
other connection paths are not exercised by q10ctl tests.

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
reported missing and `collect-logs`/`finalize` fail closed instead of guessing.
The device-side selection in `live` uses the same naming contract.

`Q10_MAX_LOG_BYTES` must be a non-negative integer (default `33554432`);
`0` explicitly disables trimming. Invalid or negative values fail closed with
a clear error. **Trimming applies only to the legacy `capture`/`collect-logs`
one-shot paths**; `finalize` always archives the complete log without trimming
and verifies it against device size/cksum.

## Two-phase runtime performance collection

### A. During the test: `q10ctl live`

`live` is a low-frequency host-side poller using the existing SSH connection.
It creates a unique run archive under `out/logs/test-runs/<run_id>/` (or
resumes an existing live-session with `--run-id`). It never transfers the full
log or runs compression during the test.

Each poll is one bounded read-only SSH request (`sh -s` script over `plink`):

1. Process state (`pidin ar` RetroArch lines).
2. Current device log selection, file name, size, mtime and a short first-256
   byte fingerprint (no full-file checksum during live polling).
3. Only new bytes after the stored byte offset, capped by hard limits:
   - `--interval`: default `10 s`, allowed `2..60 s`
   - `--duration`: default `1800 s`, max `7200 s`; SIGINT/SIGTERM stops early
     and still writes the session summary/state
   - single SSH poll timeout: `12 s`
   - max new bytes per poll: `4096`
   - backlog skip threshold: `131072` bytes (if more log bytes are pending,
     live polling skips to the tail chunk, records skipped bytes, and does not
     transfer a large historical backlog)
4. The remote script streams only the requested byte slice (`dd`, read-only)
   wrapped in per-poll random markers; the host validates exact byte length
   before advancing its offset.

State machine rules (`live/live-state.json`, `live/live-polls.jsonl`,
`live/live-events.jsonl`):

- First log appearance: reads from offset 0 (with backlog cap).
- Growth: advances byte offset only after a successful parse.
- Partial line: held in pending bytes (base64) until newline; never emitted as
  a fragment.
- Truncation (`size < offset`), same-name replacement (first-256-byte fingerprint
  change once old size >= 256), path rotation (including a restarted RetroArch
  creating a new PID-named log), and log missing/reappear are detected and
  cause a resync: old pending/seen event state is cleared and new/old log bytes
  are never concatenated. A restart is recognized through the resulting log
  path/rotation/truncation/fingerprint change, not by independent PID history
  comparison.
- A forward backlog gap marks `resync_backlog_skip` and drops any partial first
  line instead of joining across the gap.
- SSH timeout/failure writes an error poll record (`ok:false`, duration,
  error), leaves the previous valid state/log offset untouched, and does not
  affect Q10 local logging; the next scheduled poll retries (bounded by
  `--duration`, no tight retry loop).
- Filtered events are deduplicated per active log (exact line hash); ordinary
  debug/remap/GLSL spam is discarded. Filter categories:
  - `error`: RetroArch `[ERROR]`/`[FATAL]`, signal/crash/termination lines,
    failed-load/fatal patterns
  - `warn`: RetroArch `[WARN]`
  - `lifecycle`: `VMRP:`/`[VMRP]` lines and selected RetroArch/core/GL/EGL/
    content/core load/unload/state/fast-forward lifecycle INFO lines
  - `performance`: only if a real matching performance/FPS/frame/stats line
    exists in the log (not assumed)
- Real-time info is auxiliary; the complete device log remains the primary
  evidence.

Outputs per live session: `meta.json` (kind `live-session`), `live/live-polls.jsonl`,
`live/live-events.jsonl`, `live/live-state.json`, optional resume, and session
summary (`live` object in `meta.json`). Human-readable `EVENT`/`POLL` lines go
to stderr; `--json` prints a clean JSON summary on stdout.

### B. After user confirmation: `q10ctl finalize`

`finalize --run-id <id> --user-confirmed` **refuses without `--user-confirmed`**
(exit 2, no device operation): the user must confirm the game test has ended.
Agent must not infer/declare test completion merely from one signal.

Sequence (all final operations occur only after user confirmation):

1. Acquire the single-collector host lock (fails if `live` or another
   `capture`/`collect-logs`/`finalize` is active). Existing final archives are
   never overwritten (second `finalize` fails closed).
2. Read-only device status twice separated by `--stability-wait` (default 2 s,
   max 30 s); compare selected log path, size, mtime and `cksum` to detect a
   still-changing log. Record both snapshots and `still_changing` flag.
3. Record device log path/name/size/mtime/`cksum`, process state (running vs
   not, distinct from game/test state), device tool availability (`gzip`,
   `tar`, storage) from the probe.
4. Choose compression location (`--compression`):
   - `device`: stream `gzip -c "$LOG"` over the existing SSH connection
     directly to host; **no device temporary files and no device storage
     writes**; decompress on host and verify.
   - `host`: one-shot `pscp` of the full raw log to host, then compress on host.
     This does **not** reduce network transfer (host compression only).
   - `auto` (default): device streaming gzip when device gzip is available and
     log size >= `262144` bytes (`AUTO_DEVICE_GZIP_MIN_BYTES`), otherwise host
     compression. Real-device timing/tool checks are recorded in validation
     reports; if device compression is unavailable/slow the explicit `host`
     option remains available.
5. After transfer, read-only device status is queried again; the archive is
   marked **incomplete** (exit 4, not PASS) if either pre-check differed, post
   status is unavailable/changed, raw size/cksum differs from the device, or
   compressed output is missing/invalid. Files and metadata are still kept as
   evidence.
6. Host computes streaming SHA256 for raw and compressed files; device only
   has POSIX `cksum`, so host verifies `size` + POSIX `cksum` against device
   and records SHA256 for archival.
7. Write `final.json`, update `meta.json`, write `SHA256SUMS` for the run
   archive. Original device log is never modified/deleted.

Exit code `4` means final archive was created but evidence is incomplete (e.g.
log still changing or checksum/size mismatch); it is not a PASS.

#### Archive layout for a live/final run

```
out/logs/test-runs/<run_id>/
  meta.json                 # run_id, label, profile, live summary, final object
  final.json                # final verification/compression/status detail
  SHA256SUMS                # host-computed hashes of every file in run dir
  live/
    live-state.json         # last committed offset/pending/dedupe state
    live-polls.jsonl        # one record per poll/attempt (time, duration, bytes, action, error)
    live-events.jsonl       # filtered events linked to run_id/poll_index/time/log/offset
    final-attempts.jsonl    # finalize attempt records (including failures)
  logs/
    log                     # complete raw device log snapshot (exact bytes)
    log.gz                  # gzip archive (streamed device-side or host-side)
```

`test-runs/` is kept out of git by a generated `test-runs/.gitignore`
containing `*`. Existing runs are never reused or overwritten. `q10ctl` holds a
host-side `.q10ctl.lock` directory during `live`/`finalize`/`capture`/
`collect-logs`/`screenshot`; stale locks are recovered only when owner pid is
verified not alive.

## Root screenshot (`screenshot` / `capture`)

```sh
# Explicitly authorized single root libscreen screenshot (device read-only)
python3 tools/deploy/q10ctl screenshot --label manual-home --json

# Capture status/log archive plus screenshot by default; skip screenshot if needed
python3 tools/deploy/q10ctl capture --label manual-snapshot --json
python3 tools/deploy/q10ctl capture --label manual-logs --no-screenshot --json
```

- Implementation (`q10ctl` 1.4): root SSH launches existing system Python 3.2
  via `/base/bin/on -A allow,setuid,all,inherit /usr/bin/setuidgid apps
  /usr/bin/python3.2` (BB10 Python disables `-c` for euid 0 and restricts
  script main paths to trusted paths). `on` grants only the process-scoped
  `PROCMGR_AID_SETUID` ability to the single helper process tree so
  `os.setuid(0)` can restore root euid after `setuidgid apps` (this was observed
  to be required after a Q10 reboot); it does not change persistent device
  security configuration. The Host feeds a fixed helper script over SSH stdin.
  The helper `ctypes`-loads `libscreen.so.1`, creates a
  `SCREEN_DISPLAY_MANAGER_CONTEXT` (flags `8`, requiring euid 0 and
  read/write access to `/dev/screen/.dpymgr`), creates an RGBA8888
  native/read/write pixmap sized to the first display with positive size,
  calls `screen_read_display(disp, buf, 0, NULL, 0)`, reads the raw stride
  buffer once with `ctypes.string_at`, and streams those raw stride bytes to SSH
  stdout in 64 KiB `os.write` chunks (no per-pixel Python conversion on the
  device). QNX `SCREEN_FORMAT_RGBA8888` readback on Q10/armle is stored in
  little-endian **BGRA** byte order; the helper records `pixel_order="BGRA"`
  and the Host validates it, crops row padding, swaps R/B to tightly packed
  RGB (`bgra_raw_to_rgb`), and encodes PNG using stdlib `zlib`/`struct`. No
  device file is written and no PathTrust state is changed by the production
  path.
- Confirmed device result: 720×720 primary display (2 displays, index 0,
  RGBA8888 / little-endian BGRA byte order, stride 2944, 2,119,680 raw bytes);
  alpha observed 255. Color-order bug found in Q10 Phase 0 verification
  (2026-12-26): both the earlier PPM and pre-fix raw implementations treated
  byte 0 as red, swapping red/blue (blue Q10 home/RetroArch UI appeared
  orange). Current Host conversion swaps R/B; re-captured home screenshot is
  blue (`run 20261226T034037Z-q10-phase0-final-home-clean-194603`). The earlier
  PPM-vs-raw pixel comparison proved internal consistency only, not color
  accuracy.
- Archive output for `screenshot` (and `capture`):
  - `out/logs/test-runs/<run_id>/meta.json`
  - `out/logs/test-runs/<run_id>/screenshot.png` (`width`, `height`, `bytes`,
    `sha256`, raw source sha256/bytes/stride, capture method/permission metadata,
    stage `timings` for device setup/read/copy/write/total, SSH helper session
    overhead, and Host convert/PNG/write/total)
  - `out/logs/test-runs/<run_id>/SHA256SUMS`
  - `capture` additionally stores `logs/log` (or failure status) and `status`.
- `--json` emits the result JSON; failure returns exit code `3` and records
  `screenshot.status = "failed"` with reason. Do not loop retries.
- This path does **not** call `/base/bin/screencapture`, does not write PPS
  dialog state, and does not trigger/click the system `Allow` dialog. System
  `screencapture`/gesture authorization remains manual-only per
  `Q10-DEVICE-OPERATIONS.md`; root capture is not a substitute for it.

## Root key injection (`key`)

```sh
# One tap (down + up) of a named key, with local audit
python3 tools/deploy/q10ctl key --key a --label verify-a --json

# Explicit down/up pair for a harmless modifier
python3 tools/deploy/q10ctl key --key shift --action down --label shift-down --json
python3 tools/deploy/q10ctl key --key shift --action up --label shift-up --json

# Combo (down all in order, hold, up all in reverse); harmless example
python3 tools/deploy/q10ctl key --combo shift+a --hold-ms 100 --json
```

- Implementation: same root Python/stdin bootstrap; creates
  `SCREEN_INPUT_PROVIDER_CONTEXT` (flags `2`; fallback
  `SCREEN_WINDOW_MANAGER_CONTEXT` flags `1`) requiring root access to
  `/dev/screen/.provider` (or `.winmgr`); creates a `SCREEN_EVENT_KEYBOARD`
  event, sets `SCREEN_PROPERTY_TYPE`, `SCREEN_PROPERTY_KEY_FLAGS`
  (`SYM_VALID|CAP_VALID` + `KEY_DOWN` for down; up omits DOWN),
  `SCREEN_PROPERTY_KEY_CAP=<QNX keycode>`,
  `SCREEN_PROPERTY_KEY_SYM=<QNX keycode>`, `SCREEN_PROPERTY_KEY_MODIFIERS=0`
  and `SCREEN_PROPERTY_SEQUENCE_ID`, then calls
  `screen_inject_event(display, ev)`. The earlier Phase 0 SYM-only event
  omitted `KEY_CAP`, which RetroArch's `qnx_input` reads; the in-game test with
  that code exited RetroArch, and sending both CAP and SYM restored normal
  in-game input. This is an evidence-supported mechanism explanation, not an
  isolated A/B proof of the sole trigger (see below). Tap/combo always attempts
  up events in a `finally` block after down; explicit `down` requires a later
  `up`.
- Named keys: `a`–`z`, `0`–`9`, `return`/`enter`, `escape`/`esc`,
  `backspace`, `tab`, `space`, `delete`/`del`, arrow keys, `home`,
  `menu` (`0xF067`), `send` (`0xF221`), `end`/`q10-end` (`0xF222`),
  `back` (`0xF232`, `KEYCODE_AC_BACK`), `volume-up` (`0xF21D`),
  `volume-down` (`0xF21E`), `mute` (`0xF21C`), `power` (`0xF200`),
  `shift`/`left-shift`, `right-shift`, `ctrl`/`left-ctrl`, `right-ctrl`,
  `alt`/`left-alt`, `right-alt`, `caps-lock`; explicit `0xHEX` keysyms are
  also accepted. Q10 physical mapping values were checked against device
  `/etc/system/config/keypad_bb35*.conf` and `sys/keycodes.h`.
- Limits: combo max 8 keys, hold `0..5000 ms` (default 50 ms); timeout `15 s`.
  Every invocation appends a JSON audit record (label, host, action, hold,
  key names/symbols, context flags, per-event sequence/down/rc, duration,
  error if any) to `out/logs/input-events.jsonl` (ignored local directory).
  `--action down` failure best-effort releases all attempted keys in reverse;
  `--action up` attempts every key even if one fails; per-event results are
  recorded. Exit `0` means all `screen_inject_event` calls returned 0 and the
  local audit was written (not a guarantee that UI behavior is desirable);
  `1` transport/injection failure, partial-release failure or audit write
  failure; `2` usage.
- **Safety**: explicit current-task authorization and explicit one-shot calls
  only; never automatic/looped/scripted UI sequences, never to open games,
  approve system/Allow dialogs, enter credentials, or perform destructive UI
  actions. Key injection can change focus/lock state; record and restore when
  authorized. A physical/system-level `volume-up+volume-down` hotkey is handled
  at the input/`nowplaying` layer and invokes PPS `screenPhotoSave`/
  `screencapture` (device photo + dialog side effects); **`q10ctl key` does not
  trigger that path** because `screen_inject_event` only reaches the focused
  screen/window layer (verified 2026-12-26: combo rc=0, no camera/PPS/log/UI
  change). Do not rely on `q10ctl key` for system screenshots; root libscreen
  screenshot is the capture path. System hotkey/combo support is retained for
  explicitly authorized, non-destructive tests only.

## Legacy one-shot commands

```sh
# Status (read-only; explicit task authorization required)
./tools/deploy/q10ctl status --json

# One-shot manual snapshot (NOT for live polling/full final runtime archive)
./tools/deploy/q10ctl capture --label manual-check --no-screenshot
./tools/deploy/q10ctl collect-logs --label build-cycle
```

`status` reports profile, connection, core, config digest/menu keys, selected
log path/name/size/mtime/cksum, RetroArch process, device tools and
`screenshot: available` plus `screenshot_tool` metadata. `capture`/`collect-logs`
create a new unique run archive each call; **do not call them repeatedly in a
loop**. `collect-logs` trims logs over `Q10_MAX_LOG_BYTES` (legacy behavior);
runtime performance tests must use `live` + `finalize` instead.

Exit codes: `0` success, `1` unreachable/transport/archive/key-injection
failure, `2` usage (including missing `--user-confirmed`), `3` screenshot
failed/not usable, `4` final archive created but evidence incomplete.

## Screenshot/key research findings (2026-12-26)

- `/base/usr/bin/snapshot` is a QNX OpenGL ES demo, not a screenshot tool.
- `/base/bin/screencapture` is a PPS-driven system screenshot service; its
  strings and device behavior show the Allow prompt comes from the
  `/pps/services/dialog/system-control` AlertDialog
  (`screencapture.confirmation.*`) triggered through `screenPhotoSave`; it
  saves through camera-roll APIs, not to a caller-supplied path.
- `/sbin/screen` is a screen service client, not a capture CLI.
- Custom ARM ELF execution in writable paths is blocked by QNX pathtrust
  (`Operation not permitted`); rootfs.trusted is read-only and not modified.
  The established route uses only the existing system Python/libscreen and
  root permissions, with no device files. The root helper is not a device
  script modification: it is a fixed read-only Python helper streamed over SSH
  stdin to the trusted system interpreter; no file is written on Q10.
- `libscreen` display-manager screenshot (`screen_read_display`) and input
  provider (`screen_inject_event`) both returned 0 under root; system
  `Allow` dialogs remain manual-only and are not touched by `q10ctl`.

### Root libscreen screenshot vs simulated-key system screenshot

Authorized comparison test on Q10 (2026-12-26, user explicitly authorized Q10
screenshot testing):

| Method | Measured result | Conclusion |
|---|---|---|
| Root libscreen `q10ctl screenshot` | One command; at the time of that comparison (old 1.3 PPM implementation, later superseded by 1.4 raw streaming) wall was 13.996 s for first timed capture and 12.777 s after hotkey test (device helper 11.772 s / 11.413 s; most time was QNX Python pixel conversion). Produced valid 720×720 PNG directly in Host archive; no device files/dialog/Allow. | More convenient/reliable: single explicit command, headless PNG+metadata+SHA256SUMS, fewer steps and no device write/UI side effect. Full system-shortcut + retrieval chain timing was not measured, so no measured end-to-end speed superiority is claimed. |
| Simulated key combo `q10ctl key --combo volume-up+volume-down --hold-ms 2000` | Wall 5.127 s; all four `screen_inject_event` calls rc=0; but no new `/accounts/1000/shared/camera` file, no new `nowplaying`/`screencapture` slog entries, `/pps/services/multimedia/screencapture/status` unchanged (`state:c:saved`), no dialog/UI change. | Not usable as a screenshot trigger through libscreen keyboard injection: `screen_inject_event` targets focused window/screen layer, while the system volume/screenshot hotkey is handled at the input/nowplaying layer (`button_screencapture` → `msg::screenPhotoSave` to `/pps/services/multimedia/screencapture/control`). |

System screenshot path observed in existing logs would save a PNG under
`/accounts/1000/shared/camera/IMG_*.png` (device write), show dialog/notification
and then require discovery/transfer/cleanup. Root libscreen screenshot avoids
all of those steps; the key-injection path is retained only for explicit,
authorized non-destructive input verification, not for screenshot capture.
The complete system-shortcut + retrieval timing is `NOT TESTED`; convenience
and side-effect comparison, not unmeasured speed claims, is the basis for
choosing root libscreen.

### Native helper feasibility and final raw-stream optimization (2026-12-26)

- **Previous ELF failure cause**: QNX PathTrust blocks execution of files on
  untrusted writable filesystems (`/accounts/...`, `/dev/shmem`, `/tmp`,
  `/apps/.../native...` all return `Operation not permitted` for copied/custom
  ELFs). Root UID does not bypass this. `/proc/boot/pathtrust -t <file>` reports
  the original `/base` binaries trusted and copied/helper files untrusted.
  `/proc/boot/pathtrust !<file>` returns 0 and `-t` then reports the file
  trusted, but direct ELF execution still returns `Operation not permitted`;
  bundled `on -A allow,all` / `on -A allow,able=...` did not change that.
  `PROCMGR_AID_UNTRUSTED_EXEC` is not available as a static ability through the
  bundled BB10 `on` utility (dynamic lookup returned sequential synthetic IDs
  and did not grant execution).
- **What file-level trust does allow**: after `/proc/boot/pathtrust !<path>`,
  the existing trusted system Python can `dlopen`/`ctypes.CDLL()` a marked
  shared library (`libq10test.so` returned 4242). A minimal native C library
  (`q10shot.so`, ~12.8 KiB, linked to `libscreen.so.1`) using
  `screen_read_display` and raw `write()` produced raw pixels byte-identical to
  the optimized Python raw helper. However it required uploading a temporary
  `.so` into the device task directory plus a runtime PathTrust mark; these
  marks persist in kernel/inode trust state until reboot and are broader than
  the no-device-write Python path. Native `.so` outer wall was 3.085–4.433 s
  (device total 0.685–2.334 s; device read ~12 ms; write 0.659–2.300 s) versus
  optimized Python raw helper sessions 2.99–8.13 s / device total
  0.73–3.30 s; no stable device-side advantage (network/session dominated), so
  **it was not adopted for production**.
  Temporary native test files were deleted; the runtime PathTrust entries
  persisted until an authorized normal Q10 reboot, after which the device was
  rechecked: the task directory and probe files were gone, a fresh copy to the
  old temp path reported `untrusted` and direct execution was rejected, and
  the task temporary-file scan was `0`. No persistent `/base/etc/rootfs.trusted`
  or device security setting was modified.
- **Final implementation**: optimized Python `q10ctl` 1.4 streams raw BGRA
  (QNX RGBA8888 little-endian readback) via `os.write` chunks and moves stride
  crop/BGRA->RGB/PNG to the Host. Measured
  on Q10 across seven trials (three pre-reboot, four post-reboot; final
  hardened build included): old per-pixel PPM implementation 12.8–14.0 s wall
  / 11.4–11.8 s helper; new raw implementation 4.42–10.42 s end-to-end wall
  (7 trials; median 5.73 s; includes pinned-host probe/connect and host writes),
  2.99–8.13 s helper session; device setup 10–14 ms, `screen_read_display`
  12–13 ms, copy 8–9 ms, write 0.70–3.27 s (includes stdout/SSH backpressure),
  device total 0.73–3.30 s; Host conversion 3.2–7.3 ms, PNG encode 70–102 ms,
  Host total 74–109 ms. SSH/transport/session overhead varied from 2.2–4.8 s
  across trials, so CPU work is no longer the bottleneck and remaining time
  is dominated by connection/transport/device stdout backpressure. The old
  ~11 s per-pixel Python loop on the device is eliminated. Full stage timings
  are stored in screenshot `meta.json` `timings`.

## Validation status

- Offline tests (`tools/deploy/test-q10ctl.py`, `tools/deploy/selfcheck.sh`)
  cover profile/identity/security, log selection, live filtering/state
  transitions (growth/dedupe/partial line/truncation/rotation/replacement/
  backlog/SSH failure), single-collector lock, host/device finalize paths,
  still-changing/cksum mismatch handling, no-overwrite rules, compression
  unavailable failure, root screenshot metadata/raw RGBA/PNG/archive paths, key
  aliases/script validation/combo/down/up/audit paths, and fail-closed errors.
  Current result: `test-q10ctl.py` 144 passed, 0 failed (including raw BGRA
  channel-order/stride/padding conversion, CAP/SYM key event properties,
  metadata pixel-order/length/format fail-closed checks, partial key failure
  release and audit-failure tests); `selfcheck.sh` 59 passed, 0 failed, 1
  skipped (known concurrent-prune limitation).
- Real Q10 validation (2026-12-25) is recorded in
  `docs/archive/management/Q10-RUNTIME-PERF-CAPTURE-20261225.md`. Exercised on
  Q10: new-BAR unified file logs, `status`/`live` polling, real log growth and
  process/log rotation (`resync_rotation`), filtered lifecycle/warn/performance
  events, `finalize --user-confirmed --compression host`, device size/cksum and
  Host SHA256/gzip checks, and archive SHA256SUMS verification. Q10 has no
  `gzip`, so device-side compression is unavailable and was verified only by
  the fail-closed offline test. Game-phase full log capture was limited: the
  user-observed MRP session did not leave VMRP/core lines in the archived
  device log even though the user reported a normal RetroArch exit on the
  second attempt (the cause remains unresolved); this and other untested
  scenarios are marked `NOT TESTED`/`PARTIAL`, never assumed PASS.
- Real Q10 root screenshot/key validation (2026-12-26): prior to the
  screenshot optimization reboot, `q10ctl screenshot` captured a 720×720 PNG
  and verified SHA256SUMS; `q10ctl key --key a` changed the Q10 from
  home/instant-actions to search UI, `q10ctl screenshot` captured the changed
  UI, and `q10ctl key --key back` restored the byte-identical home screenshot;
  `q10ctl key --key shift --action down` then `--action up` returned 0 for both
  single-half actions. Authorized comparison: root screenshot old PPM
  implementation timed 13.996 s/12.777 s wall (helper 11.772 s/11.413 s) and
  baseline rerun 13.035 s wall (helper 11.577 s); new raw-stream implementation
  pre-reboot 3 trials measured 4.669/5.725/6.680 s command wall
  (3.233/4.326/5.193 s helper); after the authorized reboot (which also cleared
  native PathTrust test state), the `q10ctl` 1.4 bootstrap was adjusted to use
  `/base/bin/on -A allow,setuid,all,inherit` and 3 post-reboot trials measured
  4.981/9.670/10.421 s command wall (3.457/5.124/8.128 s helper), and the
  final hardened run measured 4.419 s end-to-end wall (4.327 s internal
  command timing, 2.991 s helper), Host total 74–109 ms, all producing valid
  720×720 PNG and SHA256SUMS. Pre-reboot
  raw output matched the old PPM output pixel-for-pixel outside 504 dynamic
  status-bar pixels in the top-right (y=7–32), and post-reboot/final
  screenshots visually matched the Q10 home and lock screens. Native `.so` feasibility and PathTrust
  findings are summarized above. Simulated volume-up+volume-down combo returned
  rc=0 in 5.127 s but triggered no screen capture (camera unchanged, PPS/logs/UI
  unchanged, no new dialog). Full system-shortcut + retrieval timing is
  `NOT TESTED`; post-bootstrap-update `key` injection was not re-executed
  (marked `NOT TESTED`). No game was opened, no system `Allow` dialog was
  triggered/answered, no device temp files remain (scan 0), and runtime
  PathTrust state was cleared by the authorized normal reboot and verified.
- Q10 Phase 0 game-automation prerequisite validation (2026-12-26): backed up
  the device state and installed the latest dev BAR `dev-g6435714` plus synced
  cores (MRP `1760131243/311782`, Java `220144093/2961669`); verified in-game
  root screenshot (720×720, BGRA→RGB fixed), fixed `q10ctl key` CAP/SYM
  injection and validated `shift` opening RetroArch Quick Menu and F1
  (`0xF0BE`) closing it in game; verified MRP normal exit logs
  `SHUTDOWN → dummy core → unload/deinit` and automatic return to RetroArch
  UI (specifically an empty Quick Menu; one `backspace` reaches Main Menu);
  archived complete log via `live` + `finalize --user-confirmed` (18,373 B
  raw, cksum `627285425`, SHA256 `670e01f2...`, all checks true and
  SHA256SUMS OK); restored `content_history.lpl` and confirmed designated
  `gsscs` save tree unchanged. Full report:
  `docs/archive/management/Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`.

## Safety constraints

- Device writes: none. Commands only read process/log/status/display data and
  (for explicit `key`) inject libscreen key events; no device temp directory,
  no launch/kill/reboot, no automatic GUI automation.
- Never moved/deleted/modified: original logs, core dumps, appdata,
  `retroarch.cfg`, core `.so`, game files, system security policy.
- No automatic game launch, no playlist/config modification to trigger launch,
  no automatic permission/screenshot handling.
- Host-side lock prevents overlapping collectors; failed polls/finalization
  preserve prior valid data and append error attempts; failed screenshots stay
  in local archive metadata and are not retried in a loop.
- SSH always `-batch` with pinned host key; key/password never logged.
