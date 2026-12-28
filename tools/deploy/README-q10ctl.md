# q10ctl — Q10 capture, root libscreen screenshot/key/touch and runtime performance controller

> **Scope: CLI technical manual（`q10ctl` 命令、参数、输出/返回码、实现与当前验证结论）**。Q10 真机的授权、权限分级、锁屏/弹窗、用户数据保护、限次/人工交接与性能采集安全边界唯一权威是 [`docs/operations/Q10-DEVICE-OPERATIONS.md`](../../docs/operations/Q10-DEVICE-OPERATIONS.md)；执行任何真机操作前按该规范 §0 条件加载矩阵读取适用章节。当前任务必须明确授权 Q10 真机工作；本文件不重复政策正文。
>
> 阅读入口（按标题定位）：Requirements and connection policy · Current 1.3.6.3 profile · Two-phase runtime performance collection · Root screenshot · Root key injection · Root touch injection · Bounded keep-awake · Host background keep-awake and session · Direct content launch · Legacy one-shot commands · Exit codes · Historical research findings · Validation status · Safety constraints。

Host-side controller for the BlackBerry Q10 RetroArch + MRP setup.

```
q10ctl status [--json]
q10ctl live [--label <label>] [--run-id <id>] [--interval <s>] [--duration <s>] [--json]
q10ctl finalize --run-id <id> --user-confirmed [--compression auto|host|device]
                [--stability-wait <s>] [--json]
q10ctl screenshot --label <label> [--image-* options] [--json]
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
q10ctl capture --label <label> [--no-screenshot] [--image-* options] [--json]
q10ctl collect-logs [--label <label>] [--json]
```

`status`, `live`, `finalize`, `collect-logs`, `screenshot`, `capture` are device read-only (no device files, temporary directories, daemon, or writes). `key` and touch gestures (`click`/`swipe`/`drag`/`multitouch`) are UI-affecting root libscreen input injections with local audit; touch gestures share one bounded pointer-event engine. `keep-awake` creates one bounded transparent root libscreen window with `KEEP_AWAKE` idle mode while active; it writes no device files and changes no persistent config, and stops on duration expiry or signal/connection close. `keep-awake --background` runs a detached bounded Host supervisor (`--status`/`--stop` manage it and verify cleanup); `session` wraps one bounded Host test command with automatic keep-awake lifecycle, device-state capture, interrupt cleanup, optional live polling and a local run archive. `launch` writes one application-private one-shot request file (validated content/core paths) and invokes BarDeploy `-launchApp` once. `live` + `finalize` implement the two-phase runtime performance collection policy: during a test RetroArch/core writes the complete log locally and Host performs low-frequency filtered incremental polling only; after the user confirms the test ended one final full-log archive is fetched (compressed either by streaming device-side `gzip` over SSH or after a host-side one-shot `pscp` transfer), verified and archived.

Device-side writes are limited to `launch`'s one-shot app-private request (consumed/deleted by RetroArch), libscreen event injection, and local Host audit/archive files. No device daemon/temp directory, no kill/reboot, no config/playlist modification, no arbitrary UI automation; `q10ctl` is intentionally game-agnostic (no per-game paths/coordinates/automation scripts embedded). Authorization, lock-screen, credential, data-protection and handoff rules are in `Q10-DEVICE-OPERATIONS.md` §1/§5/§6/§7 and are not duplicated here.

## Requirements and connection policy

- Python 3 (standard library for core; Pillow is optional at runtime for Agent image optimization and required by `test-q10ctl.py` validation; if unavailable the lossless `screenshot.png` is used as the Agent image)
- PuTTY `plink` and `pscp` on `PATH`
- SSH key `q10-root/keys/id_rsa.ppk` (protected, never copied/logged)
- Fixed address probe order for `q10ctl`:
  1. `192.168.123.108`
  2. `169.254.0.1`
  3. `100.74.248.99`

The host key is pinned to `SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU` and passed to every `plink`/`pscp` call via `-hostkey` together with `-batch`. It cannot be overridden, checking is never disabled, and an unknown/mismatched key fails the run. Address probing switches address only; no network configuration is touched.

Only three external transport/log overrides are supported: `PLINK`, `PSCP`, and `Q10_MAX_LOG_BYTES`; Host image optimization additionally supports the `Q10CTL_IMAGE_*` overrides documented under Root screenshot. SSH user (`root`), key path, host key, fixed address order, profile identity and paths are fixed constants and cannot be overridden by environment variables. `launch` additionally requires the `Q10_PASSWORD` environment variable for device BarDeploy authentication (not logged; passed to legacy Java BarDeploy `-password` argv) and fixed toolchain/Java 8 paths; it adds no host/key/path override. `live`/`finalize` do not add any host/hostkey/key override.

Other existing repo transport paths (`deploy-136.sh` LAN/USB/Tailscale with its explicit deployment overrides, `migrate-content-136.sh` explicit host) are not reimplemented here; any runtime performance collection through any supported transport must follow the same two-phase policy (see `Q10-DEVICE-OPERATIONS.md` §10 and `AGENT-POLICY.md` §14). This tool validates its own fixed Tailscale/address-list path; other connection paths are not exercised by q10ctl tests.

## Current 1.3.6.3 profile (default)

- Package-Name: `com.RetroArch`
- Package-Id: `gYABgCVlRf6IPt9rEjoC-3ISxas`
- Full application ID: `com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
- Version: `1.3.6.3`
- App dir: `/apps/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas`
- Cores: `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/data/cores/vmrp_libretro_qnx.so`
- Config: `/accounts/1000/shared/misc/retroarch/retroarch.cfg`
- Log directory: `/accounts/1000/appdata/com.RetroArch.gYABgCVlRf6IPt9rEjoC.3ISxas/logs`

Expected core identity is computed offline from the repository artifact `artifacts/cores/vmrp_libretro_qnx.so` (current tracked artifact cksum/size `2095846700 / 307122`). If that local artifact is unavailable, `status` reports `core` as `unverified` (`match: null`) rather than a false match or an old 1.0.2 checksum.

Device log selection is read-only: the probe checks only the profile log directory for the fixed historical name `log` and current-format `retroarch-YYYYMMDD-HHMMSS-PID.log` files. Current-format files are preferred by timestamp/PID/collision-suffix numeric order; the historical fixed name is accepted only as a fallback when no timestamped log exists. Paths outside the profile log directory are rejected. If no candidate exists, `logs` is reported missing and `collect-logs`/`finalize` fail closed instead of guessing. The device-side selection in `live` uses the same naming contract.

`Q10_MAX_LOG_BYTES` must be a non-negative integer (default `33554432`); `0` explicitly disables trimming. Invalid or negative values fail closed with a clear error. **Trimming applies only to the legacy `capture`/`collect-logs` one-shot paths**; `finalize` always archives the complete log without trimming and verifies it against device size/cksum.

## Two-phase runtime performance collection

### A. During the test: `q10ctl live`

`live` is a low-frequency host-side poller using the existing SSH connection. It creates a unique run archive under `out/logs/test-runs/<run_id>/` (or resumes an existing live-session with `--run-id`). It never transfers the full log or runs compression during the test.

Each poll is one bounded read-only SSH request (`sh -s` script over `plink`):

1. Process state (`pidin ar` RetroArch lines).
2. Current device log selection, file name, size, mtime and a short first-256-byte fingerprint (no full-file checksum during live polling).
3. Only new bytes after the stored byte offset, capped by hard limits:
   - `--interval`: default `10 s`, allowed `2..60 s`
   - `--duration`: default `1800 s`, max `7200 s`; SIGINT/SIGTERM stops early and still writes the session summary/state
   - single SSH poll timeout: `12 s`
   - max new bytes per poll: `4096`
   - backlog skip threshold: `131072` bytes (if more log bytes are pending, live polling skips to the tail chunk, records skipped bytes, and does not transfer a large historical backlog)
4. The remote script streams only the requested byte slice (`dd`, read-only) wrapped in per-poll random markers; the host validates exact byte length before advancing its offset.

State machine rules (`live/live-state.json`, `live/live-polls.jsonl`, `live/live-events.jsonl`):

- First log appearance: reads from offset 0 (with backlog cap).
- Growth: advances byte offset only after a successful parse.
- Partial line: held in pending bytes (base64) until newline; never emitted as a fragment.
- Truncation (`size < offset`), same-name replacement (first-256-byte fingerprint change once old size >= 256), path rotation (including a restarted RetroArch creating a new PID-named log), and log missing/reappear are detected and cause a resync: old pending/seen event state is cleared and new/old log bytes are never concatenated. A restart is recognized through the resulting log path/rotation/truncation/fingerprint change, not by independent PID history comparison.
- A forward backlog gap marks `resync_backlog_skip` and drops any partial first line instead of joining across the gap.
- SSH timeout/failure writes an error poll record (`ok:false`, duration, error), leaves the previous valid state/log offset untouched, and does not affect Q10 local logging; the next scheduled poll retries (bounded by `--duration`, no tight retry loop).
- Filtered events are deduplicated per active log (exact line hash); ordinary debug/remap/GLSL spam is discarded. Filter categories:
  - `error`: RetroArch `[ERROR]`/`[FATAL]`, signal/crash/termination lines, failed-load/fatal patterns
  - `warn`: RetroArch `[WARN]`
  - `lifecycle`: `VMRP:`/`[VMRP]` lines and selected RetroArch/core/GL/EGL/content/core load/unload/state/fast-forward lifecycle INFO lines
  - `performance`: only if a real matching performance/FPS/frame/stats line exists in the log (not assumed)
- Real-time info is auxiliary; the complete device log remains the primary evidence.

Outputs per live session: `meta.json` (kind `live-session`), `live/live-polls.jsonl`, `live/live-events.jsonl`, `live/live-state.json`, optional resume, and session summary (`live` object in `meta.json`). Human-readable `EVENT`/`POLL` lines go to stderr; `--json` prints a clean JSON summary on stdout.

### B. After user confirmation: `q10ctl finalize`

`finalize --run-id <id> --user-confirmed` **refuses without `--user-confirmed`** (exit 2, no device operation): the user must confirm the game test has ended. Agent must not infer/declare test completion merely from one signal.

Sequence (all final operations occur only after user confirmation):

1. Acquire the single-collector host lock (fails if `live` or another `capture`/`collect-logs`/`finalize` is active). Existing final archives are never overwritten (second `finalize` fails closed).
2. Read-only device status twice separated by `--stability-wait` (default 2 s, max 30 s); compare selected log path, size, mtime and `cksum` to detect a still-changing log. Record both snapshots and `still_changing` flag.
3. Record device log path/name/size/mtime/`cksum`, process state (running vs not, distinct from game/test state), device tool availability (`gzip`, `tar`, storage) from the probe.
4. Choose compression location (`--compression`):
   - `device`: stream `gzip -c "$LOG"` over the existing SSH connection directly to host; **no device temporary files and no device storage writes**; decompress on host and verify.
   - `host`: one-shot `pscp` of the full raw log to host, then compress on host. This does **not** reduce network transfer (host compression only).
   - `auto` (default): device streaming gzip when device gzip is available and log size >= `262144` bytes (`AUTO_DEVICE_GZIP_MIN_BYTES`), otherwise host compression. Real-device timing/tool checks are recorded in validation reports; if device compression is unavailable/slow the explicit `host` option remains available.
5. After transfer, read-only device status is queried again; the archive is marked **incomplete** (exit 4, not PASS) if either pre-check differed, post status is unavailable/changed, raw size/cksum differs from the device, or compressed output is missing/invalid. Files and metadata are still kept as evidence.
6. Host computes streaming SHA256 for raw and compressed files; device only has POSIX `cksum`, so host verifies `size` + POSIX `cksum` against device and records SHA256 for archival.
7. Write `final.json`, update `meta.json`, write `SHA256SUMS` for the run archive. Original device log is never modified/deleted.

Exit code `4` means final archive was created but evidence is incomplete (e.g. log still changing or checksum/size mismatch); it is not a PASS.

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

`test-runs/` is kept out of git by a generated `test-runs/.gitignore` containing `*`. Existing runs are never reused or overwritten. `q10ctl` holds a host-side `.q10ctl.lock` directory during `live`/`finalize`/`capture`/`collect-logs`/`screenshot`; stale locks are recovered only when owner pid is verified not alive.

## Root screenshot (`screenshot` / `capture`)

```sh
# Explicitly authorized single root libscreen screenshot (device read-only)
python3 tools/deploy/q10ctl screenshot --label manual-home --json

# Capture status/log archive plus screenshot by default; skip screenshot if needed
python3 tools/deploy/q10ctl capture --label manual-snapshot --json
python3 tools/deploy/q10ctl capture --label manual-logs --no-screenshot --json
```

- Implementation (`q10ctl` 1.10): root SSH launches existing system Python 3.2 via `/base/bin/on -A allow,setuid,all,inherit /usr/bin/setuidgid apps /usr/bin/python3.2` (BB10 Python disables `-c` for euid 0 and restricts script main paths to trusted paths). `on` grants only the process-scoped `PROCMGR_AID_SETUID` ability to the single helper process tree so `os.setuid(0)` can restore root euid after `setuidgid apps` (observed to be required after a Q10 reboot); it does not change persistent device security configuration. The Host feeds a fixed helper script over SSH stdin. The helper `ctypes`-loads `libscreen.so.1`, creates a `SCREEN_DISPLAY_MANAGER_CONTEXT` (flags `8`, requiring euid 0 and read/write access to `/dev/screen/.dpymgr`), creates an RGBA8888 native/read/write pixmap sized to the first display with positive size, calls `screen_read_display(disp, buf, 0, NULL, 0)`, reads the raw stride buffer once with `ctypes.string_at`, and streams those raw stride bytes to SSH stdout in 64 KiB `os.write` chunks (no per-pixel Python conversion on the device).
- Host validates transferred `width`/`height`/`stride`/`format`/`pixel_order`/`raw_bytes`, exact payload length/limits and optional `raw_sha256`; supported 32-bit formats and RGBA/RGBX byte-order permutations select R/G/B channels. Only row stride padding is removed; image content/edges are never cropped. Unsupported/incomplete/inconsistent metadata fails closed (exit `3`, no image file). QNX Q10 readback is normally little-endian BGRA (`pixel_order="BGRA"`), but Host no longer hardcodes that order.
- Host always writes immutable lossless full-resolution `screenshot.png` (stdlib `zlib`/`struct` PNG) and records source metadata plus device/transport/Host timings (`validate_ms`, `convert_ms`, `png_ms`, `write_ms`, `optimize_ms`, `total_ms`).
- Agent image optimization (`q10ctl` 1.10) runs inside `screenshot`/`capture` after the lossless PNG. Defaults are provider/model-independent: enabled, lossless WebP (`format=webp`, `mode=lossless`, `method=4`), native resolution (`max_width=max_height=0`), `quality=90` only for lossy mode, crop off. It writes independent `screenshot.optimized.<ext>`, verifies decoded dimensions and lossless RGB pixels, and records params/sizes/SHA256/timings in `screenshot.optimization`. Lossless WebP is pixel-exact and smaller on samples (720×720 UI 509,489→347,214 B; 531,941→320,458 B). Any failure (Pillow unavailable, unsupported/invalid config, encoder/verification error, existing output) records `optimization.status="fallback"` and exposes original `screenshot.png` as `agent_image`; capture still succeeds. Only file size is measured; visual token/model cost reduction is **NOT VERIFIED**.
- `screenshot.agent_image` (and top-level `agent_image`) gives exact Agent input: `file`, `path`, `file_uri`, `media_type`, `format`, `width`, `height`, `bytes`, `sha256`, `status` (`optimized`/`fallback_original`/`disabled_original`), `source` (`optimized`/`lossless_original`), `fallback`, `recommended_tool="read"`; consumers must use that path rather than assume `screenshot.png`.
- Overrides (CLI wins over env): `--image-optimize`/`--no-image-optimize` (`Q10CTL_IMAGE_OPTIMIZE`), `--image-format {webp,png,jpeg}` (`Q10CTL_IMAGE_FORMAT`), `--image-mode {lossless,lossy}` (`Q10CTL_IMAGE_MODE`), `--image-quality 1..100` (`Q10CTL_IMAGE_QUALITY`), `--image-method 0..6` (`Q10CTL_IMAGE_METHOD`), `--image-max-width`/`--image-max-height` (`Q10CTL_IMAGE_MAX_WIDTH`/`MAX_HEIGHT`, 0=off), `--image-crop X,Y,W,H` (`Q10CTL_IMAGE_CROP`). PNG is lossless-only; JPEG requires lossy.
- Black-bar/letterbox crop is off by default and never guessed from pixels; only explicit crop config affects the optimized copy (original stays full-resolution) and records requested/applied region/reason; invalid/out-of-bounds crop falls back to no crop.
- OpenCode v2.6.7 baseline: `read`/attachments accept PNG/JPEG/GIF/WebP up to 20 MiB source; default `media.image` is `auto_resize=true`, `max_width=2000`, `max_height=2000`, `max_base64_bytes=5242880` (over-limit images may be downscaled/re-encoded; within limits pass through without q10ctl-induced rescaling/crop/chunking). OpenCode does not auto-intercept q10ctl output; minimal integration is explicit `read` on `screenshot.agent_image.path`/`file_uri` (not automatic attachment replacement). Actual receipt was verified by `read` on optimized WebP text/UI fixture and actual raw image (`docs/archive/management/Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md`); provider/model changes require re-checking image input support/limits and may use lossless fallback.
- Archive output for `screenshot` (and `capture`): `meta.json` (`screenshot.agent_image`/`optimization`/`optimized`, timings), lossless `screenshot.png`, independent `screenshot.optimized.<ext>` when successful, and `SHA256SUMS` covering both; `capture` also stores `logs/log`/`status`.
- `--json` emits result JSON including `agent_image` path; Host/PNG failure returns exit `3` with `screenshot.status="failed"`; optimization failure falls back to original rather than failing capture. Do not loop retries.
- This path does **not** call `/base/bin/screencapture`, does not write PPS dialog state, and does not trigger or require the system `Allow` dialog. Root libscreen capture is the standard q10ctl screenshot path within an authorized task; the system `screencapture` path is not used by q10ctl and its own confirmation dialog is outside this mechanism (never auto-confirmed by q10ctl).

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

- Implementation: same root Python/stdin bootstrap; creates `SCREEN_INPUT_PROVIDER_CONTEXT` (flags `2`; fallback `SCREEN_WINDOW_MANAGER_CONTEXT` flags `1`) requiring root access to `/dev/screen/.provider` (or `.winmgr`); creates a `SCREEN_EVENT_KEYBOARD` event, sets `SCREEN_PROPERTY_TYPE`, `SCREEN_PROPERTY_KEY_FLAGS` (`SYM_VALID|CAP_VALID` + `KEY_DOWN` for down; up omits DOWN), `SCREEN_PROPERTY_KEY_CAP=<QNX keycode>`, `SCREEN_PROPERTY_KEY_SYM=<QNX keycode>`, `SCREEN_PROPERTY_KEY_MODIFIERS=0` and `SCREEN_PROPERTY_SEQUENCE_ID`, then calls `screen_inject_event(display, ev)`. Phase 0 fixed the SYM-only event that omitted `KEY_CAP` (which RetroArch's `qnx_input` reads); sending both CAP and SYM restored normal in-game input (evidence-supported mechanism explanation; historical details in the Phase 0/1 reports). Tap/combo always attempts up events in a `finally` block after down; explicit `down` requires a later `up`.
- Named keys: `a`–`z`, `0`–`9`, `return`/`enter`, `escape`/`esc`, `backspace`, `tab`, `space`, `minus`/`hyphen` (`0x2D`), `equals`/`equal` (`0x3D`), `delete`/`del`, arrow keys, `home`, `menu` (`0xF067`), `send` (`0xF221`), `end`/`q10-end` (`0xF222`), `back` (`0xF232`, `KEYCODE_AC_BACK`), `volume-up` (`0xF21D`), `volume-down` (`0xF21E`), `mute` (`0xF21C`), `power` (`0xF200`), `shift`/`left-shift`, `right-shift`, `ctrl`/`left-ctrl`, `right-ctrl`, `alt`/`left-alt`, `right-alt`, `caps-lock`; explicit `0xHEX` keysyms are also accepted. Q10 physical mapping values were checked against device `/etc/system/config/keypad_bb35*.conf` and `sys/keycodes.h`.
- Limits: combo max 8 keys, hold `0..5000 ms` (default 50 ms); timeout `15 s`. Every invocation appends a JSON audit record (label, host, action, hold, key names/symbols, context flags, per-event sequence/down/rc, duration, error if any) to `out/logs/input-events.jsonl` (ignored local directory). `--action down` failure best-effort releases all attempted keys in reverse; `--action up` attempts every key even if one fails; per-event results are recorded. Exit `0` means all `screen_inject_event` calls returned 0 and the local audit was written (not a guarantee that UI behavior is desirable); `1` transport/injection failure, partial-release failure or audit write failure; `2` usage.
- Safety/authorization for `key` and all touch gestures is defined in `Q10-DEVICE-OPERATIONS.md` §1/§4.2/§5/§7; each call is audited, bounded sequences require observed known UI, and no unbounded loops/blind clicks/credential or destructive UI actions are allowed. `q10ctl key` does **not** trigger the physical/system-level `volume-up+volume-down` screenshot hotkey (verified 2026-12-26: combo rc=0, no camera/PPS/log/UI change); that hotkey is handled at the input/nowplaying layer via `screenPhotoSave`/`screencapture` and is not a q10ctl capture path (research details in `docs/archive/management/Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`).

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

- Implementation: all four commands use the same root Python/libscreen bootstrap and input-provider context, feeding a bounded list of pointer events to one helper. Event types are `SCREEN_EVENT_MTOUCH_TOUCH` (100), `SCREEN_EVENT_MTOUCH_MOVE` (101) and `SCREEN_EVENT_MTOUCH_RELEASE` (102). Properties are set in order: `TYPE`, `DEVICE_INDEX=10`, `TOUCH_ID`, `TOUCH_ORIENTATION=1`, `TOUCH_PRESSURE=1`, `TOUCH_TYPE=FINGER(0)`, `SEQUENCE_ID`, then `POSITION(35)`, `SIZE(40)` `{5,5}`, `SOURCE_POSITION(41)` `{x,y}`, `SOURCE_SIZE(42)`; arrays before `TYPE` fail. Each pointer id is tracked; a `finally` block releases any pointer still down if an injection fails partway through. Delays are applied after each event (hold on down, per-step movement delays, end hold before up).
- Geometry/limits (fixed safety bounds, not tunable): coordinates `0..4095`; max 8 concurrent pointer ids (`0..7`); path max 16 waypoints; duration `0..5000 ms` (default 300); steps `1..32` (default 12, path segments always receive at least one step); start/end hold `0..5000 ms`; max 512 events per invocation and max 15000 ms total delay; helper timeout 30 s. Coordinates, pointer ids, paths, durations and steps are explicit caller arguments; no game-specific coordinates/names are embedded.
- Audit: `click` keeps the `q10ctl/click-event/1` record (single tap down/release, default hold 80 ms); `swipe`/`drag`/`multitouch` write `q10ctl/touch-event/1` with `gesture`, points/pointer parameters, movement `gesture_duration_ms`, measured command `duration_ms` and the per-event result list. Exit `0` means all injections returned 0 and audit succeeded; `1` injection/transport/partial-release/audit failure; `2` usage.
- Safety/authorization and passwordless-vs-password lock-screen rules are in `Q10-DEVICE-OPERATIONS.md` §1/§4.2/§5/§7 (passwordless unlock only via bounded explicit upward swipe, max 2 attempts per lock episode; password lock auto-input `BLOCKED — MANUAL INPUT REQUIRED`). Historical device validation (single tap changing game screen; property-order failure; Phase 3 shared-engine/fixture validation) is recorded in `Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`、`Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`、`Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`.

## Bounded keep-awake (`keep-awake`)

```sh
# Hold a transparent KEEP_AWAKE window for a bounded session (default 1800 s,
# max 14400 s). Stop earlier with Ctrl-C/SIGTERM or by closing the host session.
python3 tools/deploy/q10ctl keep-awake --duration 600 --label long-test --json
```

- Mechanism: root Python 3.2 + libscreen, `SCREEN_WINDOW_MANAGER_CONTEXT` (flags `1`, `/dev/screen/.winmgr` required). Creates a 16x16 RGBA8888 window at `0,0`; sets `SELF_LAYOUT=1` (103), `ZORDER=100000` (54), `VISIBLE=1` (51) before other properties and again after `screen_post_window` (post resets both), `FORMAT=RGBA8888` (8), `USAGE=NATIVE|READ|WRITE` (14), `BUFFER_SIZE`/`SIZE` `16x16`, `TRANSPARENCY=SOURCE_OVER` (3), `SENSITIVITY=NEVER` (2), `IDLE_MODE=KEEP_AWAKE` (1), `GLOBAL_ALPHA=255`, and a zeroed transparent buffer (pixel alpha 0) created with `screen_create_window_buffers(1)` then posted and flushed. It reads display `SCREEN_PROPERTY_KEEP_AWAKES` (82) before/after and refuses success unless the count increases.
- Stop/cleanup: helper emits `READY` JSON, then a newline heartbeat each second; it stops on duration expiry, SIGTERM/SIGINT, closed stdout/session, changed parent PID, or if `KEEP_AWAKE` drops unexpectedly. `finally` destroys the window/context, opens a fresh context to query display `KEEP_AWAKES`, and requires the query to succeed and return exactly the pre-activation baseline (`cleanup_baseline_confirmed=true`), then emits `DONE` JSON. Host `cmd_keep_awake` fails closed unless helper rc=0, READY/DONE ok, window and context destroyed, explicit `cleanup_baseline_confirmed=true`, and integer baseline/active/cleanup readings satisfy active > baseline and cleanup == baseline. Exit `0` success, `1` execution/cleanup failure, `2` invalid duration. No BAR, daemon, device file, PPS write, or persistent device configuration is created; normal auto-lock behavior resumes when the window is destroyed.
- Scope/limits: duration `1..14400 s` (default `1800 s`). This is a runtime test aid within an explicitly authorized Q10 test task; it does not modify the device lock timeout or bypass lock-screen authentication. It requires no password/credential (`Q10_PASSWORD` is not used). Every call is bounded and can be stopped by terminating the host command/SSH connection. Local SIGINT/SIGTERM explicitly terminates the local `plink` child process and exits `130`; the emitted JSON marks `local_ssh_terminated=true` and `remote_cleanup_confirmed=false` (remote cleanup is expected via closed stdout/heartbeat or PPID change but must be verified separately, e.g. by a follow-up query).

### Host background keep-awake and session automation (introduced in q10ctl 1.9; current 1.10)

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

- **Background keep-awake (`keep-awake --background`)**: the parent process verifies reachability, creates `out/logs/test-runs/<run_id>/` with `meta.json`/`state.json`, starts a detached local supervisor (own session, single-owner lock `.q10ctl.keep-awake.lock`), waits for the helper READY and returns only when state is `active`. The supervisor hosts the same bounded remote `KEEP_AWAKE` helper (one 16x16 transparent window), continuously monitors it, stops on duration expiry or supervisor SIGINT/SIGTERM, sends a targeted remote `kill -TERM <helper pid>` for graceful DONE cleanup, then independently queries display `KEEP_AWAKES` through a fresh root libscreen context and confirms the recorded helper pid is gone from `/proc`. Archive contains `state.json`, `meta.json`, `supervisor.log`, `keep-awake-helper.log`, ready/done JSON, `cleanup-verification.json`, `SHA256SUMS`. `--status` is host-side read-only state inspection (active list + recent runs); `--stop` signals the supervisor and waits for the archived result, failing closed if DONE, independent baseline, or helper-process verification fails (a forced kill path is recorded as failed, with independent evidence). It writes no device files/PPS/config and needs no `Q10_PASSWORD`; duration remains bounded `1..14400 s` (default `1800 s`); only one background supervisor may be active.
- **Session (`session`)**: validates command/duration/poll interval before any device access, creates an `automation-session` run archive, records read-only device status + navigator/memory state (`session/device-pre.json`, `device-state-pre.json`), starts one automatic keep-awake helper, runs the Host command with stdout/stderr captured in `session/test.log` (new process session; stdin `/dev/null`), and always stops/verifies keep-awake cleanup on normal completion, command failure, helper loss, duration limit, SIGINT or SIGTERM. Command process group is terminated (SIGTERM then bounded SIGKILL) on interrupt/timeout/helper loss. After cleanup it records post device status/state and writes `meta.json` + `SHA256SUMS`. Exit codes: `0` only when command rc=0, session keep-awake READY/DONE verified, independent cleanup baseline matches, and post device state succeeds; `1` other failure or test rc non-zero, `2` usage, `124` session duration limit reached, `130` interrupted by SIGINT/SIGTERM. Session intentionally does not hold the collection lock so the wrapped Host command can itself call `q10ctl launch`/`key`/`screenshot`/`live` etc.; run `finalize --run-id <id> --user-confirmed` after the session ends when a complete log archive is required. `--poll-interval` enables existing low-frequency `live_poll_once` polling into `live/` (2..60 s, default off); auxiliary evidence, not a replacement for final complete log capture. **Output caveat**: wrapped command stdout/stderr is archived verbatim to `session/test.log` without credential redaction and without a size cap (Host-local, git-ignored); operators must not run commands that echo `Q10_PASSWORD` or other credentials inside `session` (`q10ctl launch` itself redacts secrets from its own output). SIGKILL (`kill -9`) cannot be caught: an orphaned SSH helper may hold the transparent `KEEP_AWAKE` window until its bounded duration expires (max 14400 s), and cleanup should be verified/recovered explicitly.
- **Live device/process metrics**: each live poll record also carries `collected_epoch`, `device_state` (`is_device_locked`/`e_page`/`idle_mode`/`mem_total_kb`/`mem_free_kb` from navigator state and `/proc/meminfo`) and, when a RetroArch process exists, `process_metrics` (`pid`, cumulative QNX `cpu_user_s`/`cpu_sys_s` parsed from `pidin -p <pid> -F "%u|%v"`, `map_size_bytes`/`map_phys_bytes`/`rss_wired_bytes` from `/proc/<pid>/vmstat` hex pages). All reads are low-frequency, bounded and read-only; `prof` lines from a diagnostic core are classified as `performance` events. No new device files, daemons, PPS writes, persistent settings, or higher poll limits were added.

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

- `launch` validates absolute canonical content under `/accounts/1000/removable/sdcard/ROMS/` or `/accounts/1000/shared/misc/retroarch/content/`, and a core under `<appdata>/data/cores/*.so`; rejects `..`, duplicate/trailing slashes and control characters. It refuses if RetroArch is already running or if a stale request/temp file exists. It writes `<appdata>/data/q10-launch-request` atomically (`version=1\ncore=...\ncontent=...\n`, ≤2048 B, mode 0644), verifies readback, then calls BarDeploy `-launchApp` once (legacy Java 8 + TLSv1 flags; password from `Q10_PASSWORD` env, never logged, redacted from captured output; JVM argv `-password` limitation applies). After a fixed settle wait (4 s) it checks process running + request consumed and archives `launch-request.txt`/`meta.json`/`SHA256SUMS` under `out/logs/test-runs/<run_id>/`. It never retries inside the command and never writes config/playlist/history; exit `1` on any failure, `2` on parameter/missing password.
- RetroArch integration (`projects/retroarch/frontend/drivers/platform_qnx.c`): at startup `frontend_qnx_get_environment_settings` opens the request with `O_NOFOLLOW`, requires a regular file ≤2048 B, unlinks it before parsing, strictly validates three lines/version/paths, requires regular core/content files inside permitted roots with every parent directory verified via `lstat` as a real directory (no symlinked parent traversal), and sets `rarch_main_wrap` content/core paths for the existing CLI-equivalent load path. Invalid/missing requests are consumed/ignored (log warning; normal menu startup unaffected). Host `q10ctl` validation is lexical; the on-device parser is the authoritative filesystem/symlink check. Host `tests/qnx/platform_qnx/test_platform_qnx.c` covers valid consumption, invalid root, missing file, absent request, symlink request and symlinked parent-directory refusal.
- Real Q10 validation (2026-12-26) and failure/recovery details are recorded in `Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md` (direct launch of MRP 《神兽传说》, click confirmation, abnormal stop + re-launch recovery, data restore).

## Legacy one-shot commands

```sh
# Status (read-only; explicit task authorization required)
./tools/deploy/q10ctl status --json

# One-shot manual snapshot (NOT for live polling/full final runtime archive)
./tools/deploy/q10ctl capture --label manual-check --no-screenshot
./tools/deploy/q10ctl collect-logs --label build-cycle
```

`status` reports profile, connection, core, config digest/menu keys, selected log path/name/size/mtime/cksum, RetroArch process, device tools and `screenshot: available` plus `screenshot_tool` metadata. `capture`/`collect-logs` create a new unique run archive each call; **do not call them repeatedly in a loop**. `collect-logs` trims logs over `Q10_MAX_LOG_BYTES` (legacy behavior); runtime performance tests must use `live` + `finalize` instead.

## Exit codes

`0` success, `1` unreachable/transport/archive/key-injection failure, `2` usage (including missing `--user-confirmed`), `3` screenshot failed/not usable, `4` final archive created but evidence incomplete. `session` additionally uses `124` (duration limit) and `130` (SIGINT/SIGTERM); `keep-awake` uses `1` execution/cleanup failure, `2` invalid duration; `launch` uses `1` failure, `2` parameter/missing password.

## Historical research findings

Details and measurements live in the archived reports; only current technical conclusions are kept here:

- `/base/usr/bin/snapshot` is a QNX OpenGL ES demo, not a screenshot tool. `/sbin/screen` is a screen service client, not a capture CLI.
- `/base/bin/screencapture` is a PPS-driven system screenshot service; its Allow prompt comes from `/pps/services/dialog/system-control` (`screencapture.confirmation.*`) triggered through `screenPhotoSave`; it saves through camera-roll APIs, not to a caller-supplied path. q10ctl never calls it or auto-confirms its dialog.
- Custom ARM ELF execution in writable paths is blocked by QNX PathTrust (`Operation not permitted`); rootfs.trusted is read-only and not modified. The production route uses existing system Python/libscreen/root permissions with no device files (fixed read-only helper streamed over SSH stdin).
- Native `.so` helper (`q10shot.so`) was feasible only after temporary device upload + runtime PathTrust marking; it gave no stable device-side advantage over the optimized Python raw helper and was not adopted; temporary files were removed and runtime PathTrust state cleared by an authorized reboot. See `docs/archive/management/Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`.
- Simulated `q10ctl key --combo volume-up+volume-down --hold-ms 2000` returned rc=0 in 5.127 s but triggered no screenshot (no camera file, no nowplaying/screencapture log, PPS status unchanged, no dialog/UI change): `screen_inject_event` reaches the focused window/screen layer while the system hotkey is handled at the input/nowplaying layer. Root libscreen screenshot is the standard capture path; comparison method/timing details are in `Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`.
- Optimized raw streaming (`q10ctl` 1.4+, current 1.10) moves metadata-driven stride-padding removal/pixel conversion/PNG encoding to Host; device writes raw stride bytes in 64 KiB chunks. Host also produces an independent lossless WebP Agent copy with fallback to the lossless PNG. Stage timings are stored in screenshot `meta.json` `timings`; historical trial numbers are in `Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md` and `Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md`.

## Validation status

- Offline tests (`tools/deploy/test-q10ctl.py`, `tools/deploy/selfcheck.sh`) cover profile/identity/security, log selection, live filtering/state transitions (growth/dedupe/partial line/truncation/rotation/replacement/backlog/SSH failure), single-collector lock, host/device finalize paths, still-changing/cksum mismatch handling, no-overwrite rules, compression unavailable failure, root screenshot metadata-driven raw conversion/stride padding/channel orders/validation/PNG/archive paths, Agent image optimization defaults/overrides/crop/JPEG/conflict/no-Pillow fallback/metadata paths, key aliases/script validation/combo/down/up/audit paths, touch engine/swipe/drag/multitouch bounds/audit/fail-closed paths, keep-awake/background/session helpers & cleanup, launch request/BarDeploy/redaction/refusal, and fail-closed errors. Current result (q10ctl 1.10): `test-q10ctl.py` 332 passed / 0 failed; `selfcheck.sh` 59 passed / 0 failed / 1 skipped (known concurrent-prune limitation).
- Real Q10 current-capability validation is recorded by task report (not repeated here):
  - Runtime performance (`status`/`live`/`finalize` two-phase, rotation, size/cksum/SHA256/gzip availability; Q10 has no `gzip` so device compression is offline-only and Host compression is used on device): `Q10-RUNTIME-PERF-CAPTURE-20261225.md`; unified log-chain follow-up: `Q10-UNIFIED-LOG-CHAIN-20261225.md`.
  - Root screenshot/key/touch/input compatibility (root libscreen screenshot 720×720, key CAP/SYM, click/touch engine, keymap Tab/Escape/Minus/Equals, fixture vs game boundaries): `Q10-PHASE0-AUTOMATION-PREREQUISITES-20261226.md`、`Q10-PHASE1-DIRECT-LAUNCH-TOUCH-AUTOMATION-20261226.md`、`Q10-PHASE2-POLICY-INPUT-COMPATIBILITY-20261226.md`、`Q10-PHASE3-INPUT-STATE-RELIABILITY-20261226.md`、`Q10-ROOT-CAPTURE-INPUT-INTEGRATION-20261226.md`、`Q10-NATIVE-SCREENSHOT-OPTIMIZATION-20261226.md`.
  - Bounded keep-awake (foreground/background/stop/status and cleanup baseline, normal auto-lock resumes): `Q10-KEEP-AWAKE-SECURITY-TIMER-RESET-20261226.md`、`Q10-REMOTE-AUTOMATION-KEEP-AWAKE-20261226.md`。
  - Benchmark/session/live metrics/Java optimization context: `Q10-BENCHMARK-PERFORMANCE-20261227.md`、`Q10-JAVA-PERFORMANCE-OPTIMIZATION-20261227.md`、`Q10-JAVA-PRESENT-COMPATIBILITY-STABILITY-20261227.md`。
  - Host screenshot post-processing and Agent image optimization (metadata-driven validation/conversion, lossless original, lossless WebP Agent copy, configurable overrides, fallback, actual OpenCode `read` receipt): `Q10-HOST-SCREENSHOT-IMAGE-OPTIMIZATION-20261228.md`。
- Capabilities not exercised on Q10 (device-side `gzip` path, some historical timing comparisons, specific channels/scenarios) remain `NOT TESTED` / `BLOCKED` in their reports; do not infer them from offline tests.

## Safety constraints

Device writes are limited to the one-shot `q10-launch-request` (consumed/deleted by RetroArch) and libscreen input injection with local audit; all other commands read process/log/status/display data and write only Host-local archives. No device temp directory/daemon, no kill/reboot, no config/playlist modification, no arbitrary UI automation. Original logs, core dumps, configs, core `.so`, game files, system security policy and historical backups are never moved/deleted/modified; test-affected config/history/saves are restored from backup and verified. Authorization, permission tiers, lock-screen/credential/unknown-dialog handoff, data protection, attempt limits, stop conditions and runtime performance safety are governed solely by [`Q10-DEVICE-OPERATIONS.md`](../../docs/operations/Q10-DEVICE-OPERATIONS.md) §0/§1/§5/§6/§7/§10. Host-side lock prevents overlapping collectors; failed polls/finalizations preserve prior valid data and append error attempts; failed screenshots stay in archive metadata and are not retried in a loop. SSH always uses `-batch` with pinned host key; key/password never logged.
