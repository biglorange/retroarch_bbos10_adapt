# Tool output policy (D2)

Purpose: keep build/deploy evidence, stop long logs from consuming the working
context. Only the output layer is governed here; build flags, deployment
semantics and exit codes are unchanged.

## Rules

1. A command prints a fixed summary; the full transcript goes to a log file.
2. The last line of a run is machine-readable:
   `result=ok|fail rc=<n> task=<name> log=<path> elapsed=<n>s`.
3. Logs are capped per file and pruned by count and age.
4. Nothing is silenced: failures print the matched error lines, or the first
   10 lines when no pattern matches, plus the tail.

## deploy-136.sh

- `--check` prints host, one line per item (app/config/cores/info/per-core/
  runtime/font) and a `result=` line. The full device dump goes to
  `$Q10_LOG` (default `$TMPDIR/deploy-136-logs/deploy-136-<ts>.log`).
- Each item is verified against its explicit path (`have_path`), never by
  counting suffix matches in the dump: an `ls` error line still contains the
  file name, so counting reported missing files as present.
- `Q10_LOG` names a caller-owned file and is appended to; only the default
  per-run log is truncated and pruned (`Q10_LOG_KEEP`, default 20).
- Probe progress is silent unless `Q10_VERBOSE=1`; failed probes still print
  the reason, so stdout stays a stable summary.
- `Q10_VERBOSE=1` also prints the dump (old behaviour).
- `Q10_STRICT=1` exits 1 when an item is missing or a core size drifts from
  `ra136-adapt/cores/`; default is 0 so the old contract holds.
- `Q10_LOG_KEEP` (default 20) bounds the number of check logs kept.
- `--apply` keeps its progress lines (they are the record of what was
  written) and mirrors them into the log file.

## build_cycle.sh

- `LOG_DIR` defaults to `out/logs/test-runs/cycle-<ts>-<pid>` (current consolidated layout; historical docs used `bb10-mrp/test-runs`) and is
  git-ignored; `KEEP_RUNS=8`, `MAX_AGE_DAYS=30`.
- `MAX_LOG_BYTES` defaults to 32 MiB (raised from the earlier 10 MiB proposal
  after a real 11 MB device log). **It is a trigger threshold, not a hard
  ceiling**: a capped file is `MAX_LOG_BYTES` plus the marker line (tens of
  bytes). Do not "fix" that overshoot by tightening the arithmetic.
  Oversized files keep head 1/8 + tail 7/8 with a truncation marker, so the
  size stays bounded without losing the end.
  A file that already carries the marker is left alone: head+tail+marker is
  itself a few bytes over the cap, so re-cutting would shrink it every run.
- Non-numeric `MAX_LOG_BYTES` / `KEEP_RUNS` / `MAX_AGE_DAYS` fall back to the
  defaults instead of failing arithmetic under `set -e`.
- `prune_runs` never removes the run directory it is currently writing to.
- If no error pattern matches a failed step, it prints the first 10 lines
  instead of only a tail.
- Failure diagnosis greps the untruncated log first and caps afterwards, so a
  single error line in the middle is never lost to the size limit.

## q10ctl

- `collect-logs` caps the copied device log at `Q10_MAX_LOG_BYTES`
  (default 32 MiB, same head+tail rule) and records `bytes_original` and
  `trimmed` in its JSON/human result.

## Not done on purpose

- No log aggregation service, no structured JSON event stream for build
  steps, no rewriting of build script output: the risk/benefit does not
  justify it at this project size.
- No `flock` in `prune_runs`: concurrent `build_cycle.sh` runs could still
  prune each other. Recorded as a known limitation in `tools/deploy/selfcheck.sh`
  rather than fixed speculatively.

## Self-check

`tools/deploy/selfcheck.sh` runs offline (no device, no network, no
`--apply`) against the real functions of these scripts, which expose
themselves through `BB10_SOURCE_ONLY=1` instead of having their logic copied
into the test:

| Group | Assertion |
|---|---|
| syntax | `sh -n` for both scripts, `py_compile` for `q10ctl` |
| summary accuracy | missing info/per-core report `MISSING (0/2)` / `(0/3)`; present ones report `ok` |
| log append | `Q10_LOG` keeps prior content; the default log truncates per run |
| diagnosis | an error only in the middle still reaches the terminal summary after capping |
| cap | re-capping is idempotent; one marker; capped size exceeds the threshold by the marker |
| cross-chunk | the marker is found even when it straddles a 1 MiB read boundary |
| concurrency | `SKIP` — documented known limitation |

Exit code is 0 only when every non-skipped assertion passes; failures print
the expected and actual value.
