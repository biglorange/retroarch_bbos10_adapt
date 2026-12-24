#!/bin/sh
# Automated tests for explicit source-path selection and BB10/QNX LFS64
# default configuration in the root build system. Offline; no device/BAR.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
mkdir -p /tmp/opencode
PASS=0
FAIL=0
pass() { PASS=$((PASS + 1)); printf 'PASS %s\n' "$*"; }
fail() { FAIL=$((FAIL + 1)); printf 'FAIL %s\n' "$*" >&2; }

WORK=$(mktemp -d /tmp/opencode/bb10-source-select-test-XXXXXX)
trap 'rm -rf "$WORK"' EXIT

make_repo() {
    _dir=$1; _origin=$2; shift 2
    mkdir -p "$_dir"
    git -C "$_dir" init -q
    git -C "$_dir" config user.name test
    git -C "$_dir" config user.email test@example.invalid
    git -C "$_dir" remote add origin "$_origin"
    for _m in "$@"; do
        mkdir -p "$(dirname "$_dir/$_m")"
        if [ "$_m" = "libretro-common/include" ] || [ "$_m" = "src/port/libretro" ]; then
            mkdir -p "$_dir/$_m"
            printf 'marker\n' > "$_dir/$_m/.keep"
        else
            printf 'marker\n' > "$_dir/$_m"
        fi
        git -C "$_dir" add "$_m"
    done
    git -C "$_dir" commit -q -m init
}

JAVA_FAKE="$WORK/java"
MRP_FAKE="$WORK/mrp"
RA_FAKE="$WORK/retroarch"
make_repo "$JAVA_FAKE" "https://example.invalid/nano-j2me-bb10.git" \
    CMakeLists.txt src/port/libretro/keep bb10-adapt/scripts/build-nano-136.sh
make_repo "$MRP_FAKE" "https://example.invalid/vmrp-bb10.git" \
    Makefile.qnx.native bridge.c frontends/libretro/libretro.c
make_repo "$RA_FAKE" "https://example.invalid/RetroArchBBOS10.git" \
    griffin/griffin.c libretro-common/include/keep bb10-adapt/scripts/build-retroarch-136.sh

# 1. explicit fake sources + compatibility alias through select-sources
JSON="$WORK/release.json"
python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant release-lfs64 \
    --output-dir "$WORK/out" > "$JSON"
if python3 - "$JSON" "$JAVA_FAKE" "$MRP_FAKE" "$RA_FAKE" <<'PY'
import json, os, sys
d=json.load(open(sys.argv[1]))
assert d["validation"]=="PASS"
assert d["platform"]=="bb10-qnx"
assert d["build_type"]=="release"
assert d["projects"]["java"]["source_path"]==os.path.realpath(sys.argv[2])
assert d["projects"]["mrp"]["source_path"]==os.path.realpath(sys.argv[3])
assert d["projects"]["retroarch"]["source_path"]==os.path.realpath(sys.argv[4])
assert d["projects"]["retroarch"]["branch"]=="master" or d["projects"]["retroarch"]["branch"]=="main"
assert d["projects"]["retroarch"]["head"]
assert d["retroarch_variant"]=="release-lfs64"
assert d["retroarch_lfs64"]["lfs64_enabled"] is True
assert d["retroarch_lfs64"]["extra_cflags"]=="-D_FILE_OFFSET_BITS=64"
assert d["retroarch_lfs64"]["release_eligible"] is True
assert d["retroarch_lfs64"]["canonical_variant"]=="release"
assert d["output_dir"]==os.path.realpath(d["output_dir"])
assert d["output_dir"].endswith("/out")
PY
then pass "select-sources fake worktrees + release-lfs64 alias"; else fail "select-sources fake worktrees + release-lfs64 alias"; fi

# 2. off32 diagnostic must record LFS64 disabled and not release-eligible
JSON32="$WORK/off32.json"
python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant off32 > "$JSON32"
if python3 - "$JSON32" <<'PY'
import json, sys
d=json.load(open(sys.argv[1]))
assert d["retroarch_variant"]=="off32"
assert d["retroarch_lfs64"]["lfs64_enabled"] is False
assert d["retroarch_lfs64"]["extra_cflags"]==""
assert d["retroarch_lfs64"]["release_eligible"] is False
assert d["retroarch_lfs64"]["diagnostic_no_lfs64"] is True
assert d["retroarch_lfs64"]["lfs64_config"]=="diagnostic-off"
PY
then pass "select-sources off32 records diagnostic LFS64 OFF"; else fail "select-sources off32 records diagnostic LFS64 OFF"; fi

# 3. wrong origin repository is rejected
BAD="$WORK/bad-java"
make_repo "$BAD" "https://example.invalid/wrong-repo.git" \
    CMakeLists.txt src/port/libretro/keep bb10-adapt/scripts/build-nano-136.sh
if python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$BAD" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" >"$WORK/bad.json" 2>"$WORK/bad.err"; then
    fail "wrong-origin repository accepted"
else
    if grep -q "origin does not look like the expected" "$WORK/bad.err"; then
        pass "wrong-origin repository rejected"
    else
        fail "wrong-origin rejected without clear origin error"; cat "$WORK/bad.err" >&2
    fi
fi

# 4. missing marker is rejected
BAD2="$WORK/bad-mrp"
make_repo "$BAD2" "https://example.invalid/vmrp-bb10.git" Makefile.qnx.native
if python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$JAVA_FAKE" --mrp-source "$BAD2" \
    --retroarch-source "$RA_FAKE" >"$WORK/bad2.json" 2>"$WORK/bad2.err"; then
    fail "missing source marker accepted"
else
    if grep -q "missing required source marker" "$WORK/bad2.err"; then
        pass "missing source marker rejected"
    else
        fail "missing marker rejected without clear error"; cat "$WORK/bad2.err" >&2
    fi
fi

# 5. build.sh dry-run accepts explicit paths/output-dir/alias and reports them
"$PROJECT_ROOT/build.sh" build --dry-run \
    --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant release-lfs64 \
    --output-dir "$WORK/cli-out" --artifact-label Q10_GAME_COMPATIBILITY_TEST \
    >"$WORK/cli.json" 2>"$WORK/cli.err"
if python3 - "$WORK/cli.json" "$JAVA_FAKE" "$MRP_FAKE" "$RA_FAKE" "$WORK/cli-out" <<'PY'
import json, os, sys
d=json.load(open(sys.argv[1]))
assert d["validation"]=="PASS"
assert d["projects"]["java"]["source_path"]==os.path.realpath(sys.argv[2])
assert d["projects"]["mrp"]["source_path"]==os.path.realpath(sys.argv[3])
assert d["projects"]["retroarch"]["source_path"]==os.path.realpath(sys.argv[4])
assert d["output_dir"]==os.path.realpath(sys.argv[5])
assert d["retroarch_variant"]=="release-lfs64"
assert d["retroarch_lfs64"]["lfs64_enabled"] is True
assert d["retroarch_lfs64"]["extra_cflags"]=="-D_FILE_OFFSET_BITS=64"
assert d["retroarch_lfs64"]["release_eligible"] is True
PY
then pass "build.sh --dry-run explicit paths/output-dir/alias"; else fail "build.sh --dry-run explicit paths/output-dir/alias"; fi

# 5b. canonical release through the full build CLI dry-run
"$PROJECT_ROOT/build.sh" build --dry-run \
    --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant release \
    --output-dir "$WORK/cli-release-out" >"$WORK/cli-release.json" 2>"$WORK/cli-release.err"
if python3 - "$WORK/cli-release.json" <<'PY'
import json, sys
d=json.load(open(sys.argv[1]))
assert d["validation"]=="PASS"
assert d["retroarch_variant"]=="release"
assert d["retroarch_lfs64"]["lfs64_enabled"] is True
assert d["retroarch_lfs64"]["extra_cflags"]=="-D_FILE_OFFSET_BITS=64"
assert d["retroarch_lfs64"]["canonical_variant"]=="release"
assert d["retroarch_lfs64"]["release_eligible"] is True
PY
then pass "build.sh canonical release dry-run enables LFS64"; else fail "build.sh canonical release dry-run enables LFS64"; fi

# 5c. diagnostic no-LFS64 variant is rejected by the normal build/BAR CLI
if "$PROJECT_ROOT/build.sh" build --dry-run \
    --retroarch-variant off32 --output-dir "$WORK/diag-out" \
    >"$WORK/diag.json" 2>"$WORK/diag.err"; then
    fail "normal build CLI accepted diagnostic off32"
else
    if grep -q "not allowed in normal BB10 Release/BAR builds" "$WORK/diag.err"; then
        pass "normal build CLI rejects diagnostic off32"
    else
        fail "off32 rejected without clear gate message"; cat "$WORK/diag.err" >&2
    fi
fi

# 5d. release-lfs64 compatibility alias matches canonical release LFS64 config
python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant release \
    --output-dir "$WORK/alias-a" > "$WORK/canonical.json"
python3 "$PROJECT_ROOT/tools/build/select-sources.py" \
    --root "$PROJECT_ROOT" --java-source "$JAVA_FAKE" --mrp-source "$MRP_FAKE" \
    --retroarch-source "$RA_FAKE" --retroarch-variant release-lfs64 \
    --output-dir "$WORK/alias-b" > "$WORK/alias.json"
if python3 - "$WORK/canonical.json" "$WORK/alias.json" <<'PY'
import json, sys
a=json.load(open(sys.argv[1]))["retroarch_lfs64"]
b=json.load(open(sys.argv[2]))["retroarch_lfs64"]
assert a["lfs64_enabled"] is True and b["lfs64_enabled"] is True
for key in ("lfs64_config","extra_cflags","release_eligible","canonical_variant"):
    assert a[key]==b[key], key
PY
then pass "release-lfs64 compatibility alias matches release LFS64 config"; else fail "release-lfs64 compatibility alias differs from release"; fi

# 6. default selection remains formal projects/ + canonical release
"$PROJECT_ROOT/build.sh" build --dry-run >"$WORK/default.json" 2>"$WORK/default.err"
if python3 - "$WORK/default.json" "$PROJECT_ROOT" <<'PY'
import json, os, sys
d=json.load(open(sys.argv[1]))
root=sys.argv[2]
assert d["validation"]=="PASS"
for name, rel in (("retroarch","projects/retroarch"),("java","projects/java"),("mrp","projects/mrp")):
    assert d["projects"][name]["source_path"]==os.path.realpath(os.path.join(root,rel))
assert d["retroarch_variant"]=="release"
assert d["retroarch_lfs64"]["lfs64_enabled"] is True
assert d["retroarch_lfs64"]["canonical_variant"]=="release"
assert d["retroarch_lfs64"]["release_eligible"] is True
PY
then pass "default selection uses projects/* + canonical release LFS64"; else fail "default selection uses projects/* + canonical release LFS64"; fi

# 7. invalid variant rejected
if "$PROJECT_ROOT/build.sh" build --dry-run --retroarch-variant bogus >/dev/null 2>"$WORK/variant.err"; then
    fail "invalid RetroArch variant accepted"
else
    pass "invalid RetroArch variant rejected"
fi

# 8. real worktrees (when present) validate read-only and match git identity
JWT=/home/orange/Work/00_Code/01_BB10-worktrees/java-game-compatibility
MWT=/home/orange/Work/00_Code/01_BB10-worktrees/mrp-game-compatibility
if [ -d "$JWT" ] && [ -d "$MWT" ]; then
    JHEAD=$(git -C "$JWT" rev-parse HEAD)
    MHEAD=$(git -C "$MWT" rev-parse HEAD)
    "$PROJECT_ROOT/build.sh" build --dry-run \
        --java-source "$JWT" --mrp-source "$MWT" \
        --retroarch-source "$PROJECT_ROOT/projects/retroarch" \
        --retroarch-variant release --output-dir "$WORK/real-out" \
        >"$WORK/real.json" 2>"$WORK/real.err"
    if python3 - "$WORK/real.json" "$JWT" "$MWT" "$JHEAD" "$MHEAD" <<'PY'
import json, os, sys
d=json.load(open(sys.argv[1]))
assert d["validation"]=="PASS"
assert d["projects"]["java"]["source_path"]==os.path.realpath(sys.argv[2])
assert d["projects"]["mrp"]["source_path"]==os.path.realpath(sys.argv[3])
assert d["projects"]["java"]["head"]==sys.argv[4]
assert d["projects"]["mrp"]["head"]==sys.argv[5]
assert d["projects"]["java"]["branch"]=="test/java-game-compatibility"
assert d["projects"]["mrp"]["branch"]=="test/mrp-game-compatibility"
PY
    then pass "real Java/MRP worktrees validated read-only"; else fail "real worktrees validation"; fi
else
    printf 'INFO real worktrees absent (skipped, not counted as PASS)\n'
fi

printf 'SUMMARY pass=%d fail=%d\n' "$PASS" "$FAIL"
if [ "$FAIL" -eq 0 ]; then
    echo "TEST_SOURCE_SELECTION_PASS"
    exit 0
fi
echo "TEST_SOURCE_SELECTION_FAIL"
exit 1
