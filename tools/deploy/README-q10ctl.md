# q10ctl — Q10 capture, root libscreen screenshot/key/touch and runtime performance controller

> **Q10 真机操作前强制阅读**：[`docs/operations/Q10-DEVICE-OPERATIONS.md`](../../docs/operations/Q10-DEVICE-OPERATIONS.md)（权限分级/授权/安全边界的唯一权威）。当前任务必须明确授权 Q10 真机工作；在该授权范围内，常规只读检查与有界测试自动化（`status`/`live`/`finalize`、root libscreen `screenshot`/`capture`、`launch`、带审计的 `key`/`click`/`swipe`/`drag`/`multitouch`、有界 `keep-awake` 及 Host 侧 `session`/后台保持唤醒）无需逐条再请求开发者/root 权限，敏感写操作（BAR 安装等）以及需要密码/凭据的锁屏、系统凭据、未知界面仍按规范人工处理；无凭据屏幕锁定允许按 Q10 规范 §5 有限上滑解锁（每锁屏事件最多 2 次；仅限无凭据上滑锁屏，密码锁屏自动解锁为 `BLOCKED — MANUAL INPUT REQUIRED`）。`screenshot`/`capture` 使用 root libscreen 只读显示捕获（失败 exit 3，不触发/不需要系统 Allow 弹窗）；`key` 与 `click`/`swipe`/`drag`/`multitouch` 为已审计的通用输入注入（触摸手势共享同一有界 pointer 事件引擎）；`launch` 按白名单内容/核心写应用私有一次性请求并经 BarDeploy 启动应用一次。工具保持通用，不包含特定游戏的路径映射、坐标或点击流程；坐标/内容由调用者显式提供并记录。当前默认 profile 为 `retroarch-1.3.6.3`（`com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`）；旧 1.0.2 仅保留为明确命名的非默认 legacy reference，不是当前默认，也不能通过环境变量选择。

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
q10ctl click --x <px> --y <px> [--hold-ms <ms>] [--label <label>] [--json]
q10ctl swipe (--from X,Y --to X,Y | --path "X,Y;X,Y;...")
            [--duration-ms <ms>] [--steps <n>] [--hold-ms <ms>]
            [--end-hold-ms <ms>] [--label <label>] [--json]
q10ctl drag (--from X,Y --to X,Y | --path "X,Y;X,Y;...")
           [--duration-ms <ms>] [--steps <n>] [--hold-ms <ms>]
           [--end-hold-ms <ms>] [--label <label>] [--json]
q10ctl multitouch --pointer <id:x,y> [--pointer ...] [--move <id:x,y> ...]
            [--duration-ms <ms>] [--steps <n>] [--hold-ms <ms>]
            [--end-hold-ms <ms>] [--label <label>] [--json]
q10ctl keep-awake [--duration <seconds>] [--label <label>] [--json]
q10ctl keep-awake --background [--duration <seconds>] [--label <label>] [--json]
q10ctl keep-awake --stop [--run-id <id>] [--json]
q10ctl keep-awake --status [--run-id <id>] [--json]
q10ctl session --label <label> [--duration <seconds>] [--poll-interval <seconds>]
               [--json] -- <host-command...>
q10ctl launch --content <device-path> [--core <name-or-path>]
           [--label <label>] [--json]
q10ctl capture --label <label> [--no-screenshot] [--json]
q10ctl collect-logs [--label <label>] [--json]
```

`status`, `live`, `finalize`, `collect-logs`, `screenshot`, `capture` are
device read-only (no device files, temporary directories, daemon, or writes).
`key` and touch gestures (`click`/`swipe`/`drag`/`multitouch`) are
UI-affecting root libscreen input injections with local audit; they never
launch apps/games or accept dialogs unless explicitly invoked for an observed,
authorized action. Touch gestures share one bounded pointer-event engine.
`keep-awake` creates one bounded transparent root libscreen window with
`KEEP_AWAKE` idle mode while active; it writes no device files and changes no
persistent config, and stops on duration expiry or signal/connection close.
`keep-awake --background` runs a detached bounded Host supervisor for active
continuous wake during remote debugging/continuous tests (`--status`/`--stop`
manage it and verify cleanup); `session` wraps one bounded Host test command
with automatic keep-awake start/stop, device-state capture, interrupt cleanup,
optional live polling and a local run archive.
`launch` writes one application-private one-shot request file (validated
content/core paths) and invokes BarDeploy `-launchApp` once. `live` + `finalize` implement the two-phase runtime
performance collection policy:

- **During a test**: RetroArch/core writes the complete log locally on Q10;
  the host performs low-frequency, filtered, incremental live polling only.
- **After the user confirms the test ended**: one final full-log archive is
  fetched (and compressed either by streaming device-side `gzip` over SSH or
  after a host-side one-shot `pscp` transfer), verified, and archived.
- **Screenshots**: `screenshot` and default `capture` use root libscreen
  `screen_read_display` (`SCREEN_DISPLAY_MANAGER_CONTEXT`) to capture the
  primary display to a local `screenshot.png`; the system `screencapture`/PPS
  Allow dialog path is not invoked.
- **Keys/touch**: `key` uses root libscreen `screen_inject_event`
  (`SCREEN_INPUT_PROVIDER_CONTEXT`, `.provider` rw) for explicit `tap`/`down`/
  `up`/combo events. Touch commands share a bounded pointer-event engine:
  `click` taps, `swipe`/`drag` move one pointer along an explicit
  `--from/--to` or `--path` waypoint list, and `multitouch` presses/moves/
  releases multiple explicit pointer ids; every gesture ends with guaranteed
  release cleanup. All append a local audit record to
  `out/logs/input-events.jsonl`.
- **Direct launch**: `launch` validates absolute content/core paths against
  fixed whitelist roots, atomically writes `<appdata>/data/q10-launch-request`,
  invokes host BarDeploy `-launchApp` once (requires `Q10_PASSWORD`, redacted),
  waits, and verifies process running + request consumed in a new Host run
  archive. It refuses if RetroArch is already running and never modifies
  config/playlists/history.

No device daemon, no device temporary directory, no arbitrary device writes
(`launch` writes only the app-private one-shot request), no arbitrary
RetroArch start/stop/kill/reboot, no playlist/config modification. Within a
Q10-authorized task, bounded automated sequences and known-dialog confirmation
are allowed with audit/evidence per Q10-DEVICE-OPERATIONS.md; lock screens that
require a password/credential, unknown lock/permission prompts and real system
security confirmations still require manual handoff. Passwordless screen-lock
unlock is limited to explicit bounded upward swipes (max 2 attempts per lock
episode, Q10-DEVICE-OPERATIONS.md §5). `q10ctl` is intentionally
game-agnostic: no per-game paths/coordinates/automation scripts are embedded.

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

Only three external transport/log overrides are supported: `PLINK`, `PSCP`,
and `Q10_MAX_LOG_BYTES`. SSH user (`root`), key path, host key, fixed address
order, profile identity and paths are fixed constants and cannot be overridden
by environment variables. `launch` additionally requires the `Q10_PASSWORD`
environment variable for device BarDeploy authentication (not logged; passed
to legacy Java BarDeploy `-password` argv) and fixed toolchain/Java 8 paths;
it adds no host/key/path override. `live`/`finalize` do not add any
host/hostkey/key override.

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

- Implementation (`q10ctl` 1.9): root SSH launches existing system Python 3.2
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
  dialog state, and does not trigger or require the system `Allow` dialog.
  Root libscreen capture is the standard q10ctl screenshot path within an
  authorized task; the system `screencapture` path is not used by q10ctl and
  its own confirmation dialog is outside this mechanism (never auto-confirmed
  by q10ctl).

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
  `backspace`, `tab`, `space`, `minus`/`hyphen` (`0x2D`), `equals`/`equal`
  (`0x3D`), `delete`/`del`, arrow keys, `home`,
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
- **Safety**: requires explicit current-task authorization; individual calls
  are audited, and bounded automated sequences/known-UI confirmation are
  allowed only under that explicit authorization with attempt limits and
  screenshot/evidence checks. Never use unbounded loops, blind clicks on
  unknown UI/lock screen/credentials, destructive UI actions, or unrelated
  app/game launch. Key injection can change focus/lock state; record and
  restore when authorized. A physical/system-level `volume-up+volume-down`
  hotkey is handled at the input/`nowplaying` layer and invokes PPS
  `screenPhotoSave`/`screencapture` (device photo + dialog side effects);
  **`q10ctl key` does not trigger that path** because `screen_inject_event`
  only reaches the focused screen/window layer (verified 2026-12-26: combo
  rc=0, no camera/PPS/log/UI change). Do not rely on `q10ctl key` for system
  screenshots; root libscreen screenshot is the capture path. System
  hotkey/combo support is retained for explicitly authorized, non-destructive
  tests only.

## Root touch injection (`click`/`swipe`/`drag`/`multitouch`)

```sh
# Explicit single touch tap at caller-supplied screen coordinates, audited
python3 tools/deploy/q10ctl click --x 360 --y 360 --label tap-center --json

# Explicit single-finger path swipe (linear or semicolon-separated waypoints)
python3 tools/deploy/q10ctl swipe --from 200,360 --to 520,360 \
  --duration-ms 300 --steps 12 --label swipe-right --json
python3 tools/deploy/q10ctl swipe --path "200,360;360,300;520,360" \
  --duration-ms 400 --steps 16 --label path-arc --json

# Press/hold/drag and long-press movement (hold start/end are bounded)
python3 tools/deploy/q10ctl drag --from 200,360 --to 520,360 \
  --hold-ms 700 --duration-ms 300 --end-hold-ms 100 --label longpress-drag --json

# Simultaneous independent pointers, optional per-pointer move targets
python3 tools/deploy/q10ctl multitouch --pointer 0:240,360 --pointer 1:480,360 \
  --move 0:180,360 --move 1:540,360 --duration-ms 300 --steps 12 \
  --hold-ms 120 --label two-finger --json
```

- Implementation: all four commands use the same root Python/libscreen
  bootstrap and input-provider context, feeding a bounded list of pointer
  events to one helper. Event types are `SCREEN_EVENT_MTOUCH_TOUCH` (100),
  `SCREEN_EVENT_MTOUCH_MOVE` (101) and `SCREEN_EVENT_MTOUCH_RELEASE` (102).
  Properties are set in order: `TYPE`, `DEVICE_INDEX=10`, `TOUCH_ID`,
  `TOUCH_ORIENTATION=1`, `TOUCH_PRESSURE=1`, `TOUCH_TYPE=FINGER(0)`,
  `SEQUENCE_ID`, then `POSITION(35)`, `SIZE(40)` `{5,5}`,
  `SOURCE_POSITION(41)` `{x,y}`, `SOURCE_SIZE(42)`; arrays before `TYPE` fail.
  Each pointer id is tracked; a `finally` block releases any pointer still
  down if an injection fails partway through. Delays are applied after each
  event (hold on down, per-step movement delays, end hold before up).
- Geometry/limits (fixed safety bounds, not tunable): coordinates `0..4095`;
  max 8 concurrent pointer ids (`0..7`); path max 16 waypoints;
  duration `0..5000 ms` (default 300); steps `1..32` (default 12, path
  segments always receive at least one step); start/end hold `0..5000 ms`;
  max 512 events per invocation and max 15000 ms total delay; helper timeout
  30 s. Coordinates, pointer ids, paths, durations and steps are explicit
  caller arguments; no game-specific coordinates/names are embedded.
- Audit: `click` keeps the `q10ctl/click-event/1` record (single tap
  down/release, default hold 80 ms); `swipe`/`drag`/`multitouch` write
  `q10ctl/touch-event/1` with `gesture`, points/pointer parameters, movement
  `gesture_duration_ms`, measured command `duration_ms` and the per-event
  result list. Exit `0` means all injections returned 0 and audit succeeded;
  `1` injection/transport/partial-release/audit failure; `2` usage.
- Safety: same current-task authorization, bounded sequences and observed-UI
  rules as `key`; touch gestures must not target credentials/unknown dialogs
  or destructive controls. Passwordless screen-lock unlock may use one explicit
  upward swipe attempt (max 2 attempts per lock episode; see
  Q10-DEVICE-OPERATIONS.md §5) and does not apply to password-protected lock
  screens. Password-lock auto-input is `BLOCKED — MANUAL INPUT REQUIRED`
  (Phase 3 user-authorized attempt: libscreen keyboard injection did not reach
  the navigator password input path); password/credential/unknown lock UI
  requires manual handoff. Every gesture is bounded and audited; no unbounded
  drag loop.
- Device validation (2026-12-26): prior single-tap validation in a directly
  launched game screen (test sound prompt “是否开启声音?/开启/关闭”, 720×720
  screenshot SHA256 `8d50b7e5...`) changed the screen to the game title screen
  (SHA256 `f474df89...`). Earlier attempts with only touch id/type/
  source-position returned rc=0 but produced no UI change; a property order
  error (arrays before TYPE) returned rc=-1 before injection. These failures
  remain in `.work/q10-phase0-followup/`. The system `screencapture` path is
  not used by q10ctl; password/credential lock-screen auto-input is
  `BLOCKED — MANUAL INPUT REQUIRED` and requires manual handoff. Passwordless
  screen-lock unlock is allowed only by a bounded explicit `q10ctl swipe`
  attempt (max 2 attempts per lock episode; see Q10-DEVICE-OPERATIONS.md §5)
  and does not imply password-lock auto-unlock.
- Q10 Phase 3 input automation & runtime state validation (2026-12-26):
  `q10ctl` 1.7 shared touch engine/`swipe`/`drag`/`multitouch` verified on Q10
  with `multitouchdemo.jar` (click, path swipe, long-press drag, two-finger
  static hold and independent move; MPT events 2/15/23/25/41; fixture result
  proves core pointer path only, not game support); QNX keymap `Tab`/`Escape`/
  `Minus`/`Equals` host regression PASS; `devicedemo.jar` confirmed `Tab` ->
  SOFT_LEFT, `Backspace` -> SOFT_RIGHT, `Escape` -> CLEAR core callbacks
  (`minus`/`equals` injection accepted; Java has no key mapping; current
  config binds Escape to RetroArch `input_exit_emulator`). `q10ctl` touch
  result/audit now exposes movement `gesture_duration_ms` and measured
  `duration_ms`; `PROJECT-STATE.md`/Q10 spec updated with passwordless
  screen-lock upward swipe unlock (feasible for passwordless swipe lock
  screens only; 2 lock events, 1 attempt each; max 2 attempts per lock
  episode). A user-authorized Phase 3 closure attempt to auto-enter the
  lock-screen password failed to reach the navigator password input path
  (1 complete password submission, no retry); conclusion is
  `BLOCKED — MANUAL INPUT REQUIRED`, and passwordless swipe success is not
  extrapolated to password lock screens. Current device configuration (user
  confirmed; no device operations in closure): picture unlock restored,
  auto-lock timeout 1 hour at that Phase 3 snapshot (current device config is
  auto-lock 2 minutes per `PROJECT-STATE.md`/`Q10-DEVICE-OPERATIONS.md`; the
  historical Phase 3 value is retained as dated evidence); future anti-lock
  optimization requires separate explicit authorization and does not exist
  today. Data/saves restored and
  375-entry inventory (372 saves + 3 config/history files) verified identical;
  tests: q10ctl 208/0, selfcheck 59/0/1 skipped, RetroArch host regressions +
  keymap PASS, build check/test PASS. Full report:
  `docs/archive/management/Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`.
- Q10 bounded keep-awake / Security Timer Reset (2026-12-26): `q10ctl` 1.8
  `keep-awake` validated on Q10. Active helper reports display
  `KEEP_AWAKES=1` and keeps `isDeviceLocked::notLocked` for >3 minutes without
  input (including RetroArch launch/run/exit of Pac-Man); after stop it reports
  `KEEP_AWAKES=0`, no remaining helper/RetroArch process, and normal ~2-minute
  auto-lock resumes (`passwordLocked`/`screenLocked`). No device files, PPS
  writes, persistent config, BAR, or source changes were made; test-created
  Pac-Man saves were removed and `content_history.lpl` restored to the Phase 3
  baseline. Tests: q10ctl 234/0 (including fake-libscreen helper lifecycle,
  exact-baseline cleanup/query-failure checks and process-level SIGINT/SIGTERM
  SSH-child termination), selfcheck and `./build.sh test` PASS. Full
  report: `docs/archive/management/Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`.

## Bounded keep-awake (`keep-awake`)

```sh
# Hold a transparent KEEP_AWAKE window for a bounded session (default 1800 s,
# max 14400 s). Stop earlier with Ctrl-C/SIGTERM or by closing the host session.
python3 tools/deploy/q10ctl keep-awake --duration 600 --label long-test --json
```

- Mechanism: root Python 3.2 + libscreen, `SCREEN_WINDOW_MANAGER_CONTEXT`
  (flags `1`, `/dev/screen/.winmgr` required). Creates a 16x16 RGBA8888
  window at `0,0`; sets `SELF_LAYOUT=1` (103), `ZORDER=100000` (54),
  `VISIBLE=1` (51) before other properties and again after
  `screen_post_window` (post resets both), `FORMAT=RGBA8888` (8),
  `USAGE=NATIVE|READ|WRITE` (14), `BUFFER_SIZE`/`SIZE` `16x16`,
  `TRANSPARENCY=SOURCE_OVER` (3), `SENSITIVITY=NEVER` (2),
  `IDLE_MODE=KEEP_AWAKE` (1), `GLOBAL_ALPHA=255`, and a zeroed transparent
  buffer (pixel alpha 0) created with `screen_create_window_buffers(1)` then
  posted and flushed. It reads display `SCREEN_PROPERTY_KEEP_AWAKES` (82)
  before/after and refuses success unless the count increases.
- Stop/cleanup: helper emits `READY` JSON, then a newline heartbeat each
  second; it stops on duration expiry, SIGTERM/SIGINT, closed stdout/session,
  changed parent PID, or if `KEEP_AWAKE` drops unexpectedly. `finally`
  destroys the window/context, opens a fresh context to query display
  `KEEP_AWAKES`, and requires the query to succeed and return exactly the
  pre-activation baseline (`cleanup_baseline_confirmed=true`), then emits
  `DONE` JSON. Host `cmd_keep_awake` fails closed unless helper rc=0,
  READY/DONE ok, window and context destroyed, explicit
  `cleanup_baseline_confirmed=true`, and integer baseline/active/cleanup
  readings satisfy active > baseline and cleanup == baseline. Exit `0`
  success, `1` execution/cleanup failure, `2` invalid duration. No BAR,
  daemon, device file, PPS write, or persistent device configuration is
  created; normal auto-lock behavior resumes when the window is destroyed.
- Scope/limits: duration `1..14400 s` (default `1800 s`). This is a runtime
  test aid within an explicitly authorized Q10 test task; it does not modify
  the device lock timeout or bypass lock-screen authentication. It requires
  no password/credential (`Q10_PASSWORD` is not used). Every call is bounded
  and can be stopped by terminating the host command/SSH connection. Local
  SIGINT/SIGTERM explicitly terminates the local `plink` child process and
  exits `130`; the emitted JSON marks `local_ssh_terminated=true` and
  `remote_cleanup_confirmed=false` (remote cleanup is expected via closed
  stdout/heartbeat or PPID change but must be verified separately, e.g. by a
  follow-up query).

### Host background keep-awake and session automation (q10ctl 1.9)

```sh
# Active continuous Host-side wake for remote debugging/continuous tests
# (detached bounded supervisor; default 1800 s, max 14400 s)
python3 tools/deploy/q10ctl keep-awake --background --duration 3600 \
  --label remote-debug --json
python3 tools/deploy/q10ctl keep-awake --status --json
python3 tools/deploy/q10ctl keep-awake --stop --run-id <run_id> --json

# Bounded test command with automatic keep-awake lifecycle and archive
python3 tools/deploy/q10ctl session --label smoke --duration 120 \
  --poll-interval 10 --json -- <host-command...>
```

- **Background keep-awake (`keep-awake --background`)**: the parent process
  verifies reachability, creates `out/logs/test-runs/<run_id>/` with
  `meta.json`/`state.json`, starts a detached local supervisor (own session,
  single-owner lock `.q10ctl.keep-awake.lock`), waits for the helper READY and
  returns only when state is `active`. The supervisor hosts the same bounded
  remote `KEEP_AWAKE` helper (one 16x16 transparent window), continuously
  monitors it, stops on duration expiry or supervisor SIGINT/SIGTERM, sends a
  targeted remote `kill -TERM <helper pid>` for graceful DONE cleanup, then
  independently queries display `KEEP_AWAKES` through a fresh root libscreen
  context and confirms the recorded helper pid is gone from `/proc`. Archive
  contains `state.json`, `meta.json`, `supervisor.log`, `keep-awake-helper.log`,
  ready/done JSON, `cleanup-verification.json`, `SHA256SUMS`. `--status` is
  host-side read-only state inspection (active list + recent runs); `--stop`
  signals the supervisor and waits for the archived result, failing closed if
  DONE, independent baseline, or helper-process verification fails (a forced
  kill path is recorded as failed, with independent evidence). It writes no
  device files/PPS/config and needs no `Q10_PASSWORD`; duration remains bounded
  `1..14400 s` (default `1800 s`); only one background supervisor may be active.
- **Session (`session`)**: validates command/duration/poll interval before any
  device access, creates an `automation-session` run archive, records read-only
  device status + navigator/memory state (`session/device-pre.json`,
  `device-state-pre.json`), starts one automatic keep-awake helper, runs the
  Host command with stdout/stderr captured in `session/test.log` (new process
  session; stdin `/dev/null`), and always stops/verifies keep-awake cleanup on
  normal completion, command failure, helper loss, duration limit, SIGINT or
  SIGTERM. Command process group is terminated (SIGTERM then bounded SIGKILL)
  on interrupt/timeout/helper loss. After cleanup it records post device
  status/state and writes `meta.json` + `SHA256SUMS`. Exit codes: `0` only when
  command rc=0, session keep-awake READY/DONE verified, independent cleanup
  baseline matches, and post device state succeeds; `1` other failure or
  test rc non-zero, `2` usage, `124` session duration limit reached, `130`
  interrupted by SIGINT/SIGTERM. Session intentionally does not
  hold the collection lock so the wrapped Host command can itself call
  `q10ctl launch`/`key`/`screenshot`/`live` etc. and is not blocked by a parent
  collector; run `finalize --run-id <id> --user-confirmed` after the session
  ends when a complete log archive is required. `--poll-interval` enables
  existing low-frequency `live_poll_once` polling into `live/` (2..60 s,
  default off); it is auxiliary evidence, not a replacement for final complete
  log capture. **Output caveat**: the wrapped command's stdout/stderr is
  archived verbatim to `session/test.log` without credential redaction and
  without a size cap (Host-local, git-ignored). Operators must not run
  commands that echo `Q10_PASSWORD` or other credentials inside `session`;
  `q10ctl launch` itself redacts secrets from its own output. SIGKILL (`kill
  -9`) cannot be caught: if a `session`/`keep-awake` Host process or its
  supervisor is SIGKILLed, an orphaned SSH helper may hold the transparent
  `KEEP_AWAKE` window until its bounded duration expires (max 14400 s), and
  cleanup should be verified/recovered explicitly.
- **Live device/process metrics**: each live poll record now also carries
  `collected_epoch`, `device_state` (`is_device_locked`/`e_page`/`idle_mode`/
  `mem_total_kb`/`mem_free_kb` from navigator state and `/proc/meminfo`) and,
  when a RetroArch process exists, `process_metrics` (`pid`, cumulative QNX
  `cpu_user_s`/`cpu_sys_s` parsed from `pidin -p <pid> -F "%u|%v"`,
  `map_size_bytes`/`map_phys_bytes`/`rss_wired_bytes` from `/proc/<pid>/vmstat`
  hex pages). All reads are low-frequency, bounded and read-only; `prof` lines
  from a diagnostic core are classified as `performance` events. No new
  device files, daemons, PPS writes, persistent settings, or higher poll limits
  were added.

## Direct content launch (`launch`)

```sh
# Explicit one-shot direct launch of whitelisted content; requires Q10_PASSWORD
Q10_PASSWORD="$(cat /path/to/password)" \
  python3 tools/deploy/q10ctl launch \
  --content "/accounts/1000/removable/sdcard/ROMS/path/to/content.mrp" \
  --label direct-launch --json

# Optional core basename under <appdata>/data/cores (default profile MRP core)
python3 tools/deploy/q10ctl launch --content <allowed-path> --core vmrp_libretro_qnx.so --json
```

- `launch` validates absolute canonical content under
  `/accounts/1000/removable/sdcard/ROMS/` or
  `/accounts/1000/shared/misc/retroarch/content/`, and a core under
  `<appdata>/data/cores/*.so`; rejects `..`, duplicate/trailing slashes and
  control characters. It refuses if RetroArch is already running or if a stale
  request/temp file exists. It writes `<appdata>/data/q10-launch-request`
  atomically (`version=1\ncore=...\ncontent=...\n`, ≤2048 B, mode 0644),
  verifies readback, then calls BarDeploy `-launchApp` once (legacy Java 8 +
  TLSv1 flags; password from `Q10_PASSWORD` env, never logged,
  redacted from captured output; JVM argv `-password` limitation applies).
  After a fixed settle wait (4 s) it checks process running + request consumed
  and archives `launch-request.txt`/`meta.json`/`SHA256SUMS` under
  `out/logs/test-runs/<run_id>/`. It never retries inside the command and
  never writes config/playlist/history; exit `1` on any failure, `2` on
  parameter/missing password.
- RetroArch integration (`projects/retroarch/frontend/drivers/platform_qnx.c`):
  at startup `frontend_qnx_get_environment_settings` opens the request with
  `O_NOFOLLOW`, requires a regular file ≤2048 B, unlinks it before parsing,
  strictly validates three lines/version/paths, requires regular core/content
  files inside permitted roots with every parent directory verified via
  `lstat` as a real directory (no symlinked parent traversal), and sets
  `rarch_main_wrap` content/core paths for the existing CLI-equivalent load
  path. Invalid/missing requests are consumed/ignored (log warning; normal
  menu startup unaffected). Host `q10ctl` validation is lexical; the on-device
  parser is the authoritative filesystem/symlink check. Host
  `tests/qnx/platform_qnx/test_platform_qnx.c` covers valid consumption,
  invalid root, missing file, absent request, symlink request and symlinked
  parent-directory refusal.
- Real Q10 validation (2026-12-26): build `dev-g46bdaa0-dirty`,
  BAR `out/releases/build-20261226-121536/...` installed; direct launch loaded
  MRP core + 《神兽传说》 (`[VMRP] loaded .../神兽传说.mrp`, `startVmrp: guest
  started`, new log 4377 B), request consumed, root screenshot captured title
  screen (after manual unlock due auto-lock), `click` confirmed the game's sound
  prompt, and abnormal stop (`kill -KILL`) + second `launch` recovered the game
  with new PID/log/screenshot. Logs archived in
  `.work/q10-phase0-followup/device-logs/`; full report:
  `docs/archive/management/Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`.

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
  `screencapture`/PPS Allow dialog is never invoked by root libscreen capture;
  q10ctl does not call `/base/bin/screencapture` or touch the system dialog.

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
  Current result (q10ctl 1.9): `test-q10ctl.py` 267 passed, 0 failed
  (covering raw BGRA channel-order/stride/padding conversion, CAP/SYM key
  event properties, shared touch engine/click/swipe/drag/multitouch
  events/order/bounds/audit/fail-closed paths, launch
  path/request/BarDeploy/redaction/refusal tests, metadata
  pixel-order/length/format fail-closed checks, partial key failure release
  and audit-failure tests);
  `selfcheck.sh` 59 passed, 0 failed, 1 skipped (known concurrent-prune
  limitation).
- Q10 remote automation control validation (2026-12-26, q10ctl 1.9): offline
  tests cover fake-libscreen KEEP_AWAKES query helper, device-state parsing,
  strict cleanup verification (DONE/independent KEEP_AWAKES/helper pid),
  live metric parsing/classification, process-level background
  start/status/stop/fail-closed paths, and session success/failure/helper-loss/
  timeout/SIGINT/SIGTERM/live-poll/cleanup-failure/invalid-arg paths (`267/0`).
  Real Q10 smoke: `keep-awake --background` active (`KEEP_AWAKES` 0→1),
  `--status` active supervisor, `--stop` rc=0 with helper DONE
  (`cleanup_baseline_confirmed=true`), independent query `keep_awakes=0`,
  helper pid gone; `session --poll-interval 4` ran a Host command that launched
  Java Pac-Man (`nano_j2me`) and exited via `key escape`, archived pre/post
  device state, keep-awake READY/DONE/cleanup verification, live poll records
  with real RetroArch `process_metrics` (`pid`, CPU seconds, ~19.7 MB
  `map_phys_bytes`, ~132.8 MB `map_size_bytes`) and `finalize --user-confirmed`
  completed the full log archive (`status=complete`, checks true). Test-created
  saves/content history were restored to the pre-test 375-item baseline
  (`1424324192/8330`, cfg `671725410/51449`, options `2923845768/2959`).
  Detailed report: `docs/archive/management/Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`.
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
- Q10 Phase 2 policy consolidation and input compatibility validation
  (2026-12-26): `q10ctl` 1.6 metadata/docs consolidated with task-level
  permission tiers (root libscreen capture/key/touch, one-shot whitelisted
  direct launch and bounded tests inside an authorized task; sensitive writes still
  require explicit task authorization). Host/device verification: new dev BAR
  `build-20261226-134618` (includes the one-shot launch request hardening and
  QNX pointer-count/touch-map fix `bad00947c`) installed and launched MRP
  《神兽传说》 and Java games; `q10ctl key` verified direction/confirm/cancel/
  soft keys and `shift`/F1 menu; `q10ctl click` verified MRP touch and, via
  `projects/java/tests/fixtures/multitouchdemo.jar`, Java pointer events
  (`MPT events=2`, crosshair at click coordinate). Data/saves restored and
  verified; tests: q10ctl 165/0, selfcheck 59/0/1 skipped, RetroArch host
  regressions PASS, `./build.sh test` PASS (`BASIC_TESTS 19/0`). Full report:
  `docs/archive/management/Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`.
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

- Device writes: `launch` writes only the app-private one-shot
  `q10-launch-request` (consumed/deleted by RetroArch) and launches the app
  once via BarDeploy; `key`/`click` inject libscreen events and write local
  audit. Other commands read process/log/status/display data. No device temp
  directory/daemon, no kill/reboot, no config/playlist modification, no
  arbitrary UI automation.
- Never moved/deleted/modified: original logs, core dumps, configs, core
  `.so`, game files, system security policy, historical backups; test-affected
  config/history/saves are restored from backup and verified.
- Authorization follows Q10-DEVICE-OPERATIONS.md §1: within an explicitly
  Q10-authorized task, routine read-only checks and bounded test automation
  run without per-command developer/root gates; sensitive writes/installs
  require task-level explicit authorization; lock screen/credentials/unknown
  dialogs/real system security confirmations require manual handoff. Direct
  launch uses whitelisted content/core, one-shot request and bounded attempts;
  no game-specific logic/coordinates are embedded in the tool.
- Host-side lock prevents overlapping collectors; failed polls/finalization
  preserve prior valid data and append error attempts; failed screenshots stay
  in local archive metadata and are not retried in a loop.
- SSH always `-batch` with pinned host key; key/password never logged.
