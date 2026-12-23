#!/bin/sh
# One-command BB10 build for RetroArch + MRP (MIDI/no-MIDI) + Java + NanoCoat + BAR.
# Builds the CURRENT source checkouts; fixed commits/branches/clean trees never gate.
# Usage: build-all.sh [--release [--tag TAG]]
#   default: development build using current checkout/tag at HEAD
#   --release: require a tag at current root HEAD (or explicit --tag pointing to it);
#              dirty working trees are allowed and marked with -dirty; runs basic tests.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
. "$HERE/env/qnx.sh"
. "$HERE/env/java.sh"
OUT="$PROJECT_ROOT/out"
TS=$(date +%Y%m%d-%H%M%S)
MODE=build
TAG_OVERRIDE=""
while [ $# -gt 0 ]; do
    case "$1" in
        --release)
            MODE=release; shift ;;
        --tag)
            [ $# -ge 2 ] || { echo "usage: $0 [--release [--tag TAG]]" >&2; exit 2; }
            TAG_OVERRIDE="$2"; shift 2 ;;
        *)
            echo "usage: $0 [--release [--tag TAG]]" >&2; exit 2 ;;
    esac
done
if [ "$MODE" != "release" ] && [ -n "$TAG_OVERRIDE" ]; then
    echo "error: --tag is only valid with --release" >&2
    exit 2
fi

# Projects participating in this build. The same list drives BOTH version
# aggregation and actual build steps; only participating projects contribute
# to build_dirty = root_dirty OR any(participating_project_dirty).
RAW_PARTICIPATING="${BB10_PARTICIPATING_PROJECTS:-retroarch,java,mrp,nanocoat}"
PARTICIPATING=$(python3 "$HERE/source-state.py" normalize-participating --participating "$RAW_PARTICIPATING")
for _required in retroarch java mrp; do
    case ",$PARTICIPATING," in
        *",$_required,"*) ;;
        *)
            echo "error: project '$_required' is required for BAR packaging and cannot be excluded from BB10_PARTICIPATING_PROJECTS" >&2
            exit 2 ;;
    esac
done
export BB10_PARTICIPATING_PROJECTS="$PARTICIPATING"

has_project() {
    case ",$PARTICIPATING," in
        *",$1,"*) return 0 ;;
        *) return 1 ;;
    esac
}

# Resolve aggregate version/tag before building. Git metadata is informational
# for normal builds; release requires one valid tag pointing at current HEAD
# (multiple tags require explicit --tag). Dirty state never blocks; it is
# reflected in the composite -dirty suffix.
if [ "$MODE" = "release" ]; then
    if [ -n "$TAG_OVERRIDE" ]; then
        ROOT_VERSION=$(python3 "$HERE/source-state.py" version --repo "$PROJECT_ROOT" --release --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING")
        BAR_VERSION=$(python3 "$HERE/source-state.py" bar-version --repo "$PROJECT_ROOT" --release --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING")
    else
        ROOT_VERSION=$(python3 "$HERE/source-state.py" version --repo "$PROJECT_ROOT" --release --participating "$PARTICIPATING")
        BAR_VERSION=$(python3 "$HERE/source-state.py" bar-version --repo "$PROJECT_ROOT" --release --participating "$PARTICIPATING")
    fi
else
    ROOT_VERSION=$(python3 "$HERE/source-state.py" version --repo "$PROJECT_ROOT" --participating "$PARTICIPATING")
    BAR_VERSION=$(python3 "$HERE/source-state.py" bar-version --repo "$PROJECT_ROOT" --participating "$PARTICIPATING")
fi
SAFE_VERSION=$(printf '%s' "$ROOT_VERSION" | tr -c 'A-Za-z0-9._+-' '_')
export BB10_VERSION="$ROOT_VERSION"
export BB10_BAR_VERSION="$BAR_VERSION"

mkdir -p "$OUT"/{cores,releases,manifests,logs,tmp,archive} "$OUT/logs/build-$TS"
LOG="$OUT/logs/build-$TS/build.log"
export TMPDIR="$OUT/tmp/build-tmp-$TS"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"

run() {
    _name=$1; shift
    printf '==> %s\n' "$_name"
    if "$@" >>"$OUT/logs/build-$TS/$_name.log" 2>&1; then
        printf '    PASS %s\n' "$_name"
    else
        _rc=$?
        printf '    FAIL %s (rc=%s); errors:\n' "$_name" "$_rc" >&2
        grep -nE 'error|ERROR|fatal|FAILED|undefined reference|missing' "$OUT/logs/build-$TS/$_name.log" | head -30 >&2 || true
        tail -20 "$OUT/logs/build-$TS/$_name.log" >&2 || true
        echo "    full log: $OUT/logs/build-$TS/$_name.log" >&2
        exit "$_rc"
    fi
}

set +e
(
set -e
echo "BB10 ${MODE} build $TS"
echo "version: $ROOT_VERSION"
echo "bar application version: $BAR_VERSION"
echo "participating projects: $PARTICIPATING"
echo "project root: $PROJECT_ROOT"
echo "== check-env =="
sh "$HERE/check-env.sh"
echo "== check-env passed =="
if has_project retroarch; then
    run build-retroarch sh "$PROJECT_ROOT/projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh" release-lfs64
else
    echo "==> build-retroarch (skipped: not in participating projects)"
fi
if has_project mrp; then
    run build-mrp-midi env VMRP_ENABLE_MIDI=1 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
    run build-mrp-nomidi env VMRP_ENABLE_MIDI=0 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
else
    echo "==> build-mrp (skipped: not in participating projects)"
fi
if has_project java; then
    run build-java sh "$PROJECT_ROOT/projects/java/bb10-adapt/scripts/build-nano-136.sh"
else
    echo "==> build-java (skipped: not in participating projects)"
fi
if has_project nanocoat; then
    run build-nanocoat env BUILD_DIR="$OUT/tmp/nanocoat-$TS" DIST_DIR="$OUT/cores" sh "$PROJECT_ROOT/projects/nanocoat/scripts/build-core.sh"
else
    echo "==> build-nanocoat (skipped: not in participating projects)"
fi

echo "==> package-bar"
PKG="$OUT/tmp/package-$TS"
mkdir -p "$PKG/cores" "$PKG/info"
cp -f "$OUT/cores/vmrp_libretro_qnx.so" "$PKG/cores/vmrp_libretro_qnx.so"
cp -f "$OUT/cores/nano_j2me_libretro_qnx.so" "$PKG/cores/nano_j2me_libretro_qnx.so"
cp -f "$PROJECT_ROOT/artifacts/cores/vmrp_libretro.info" "$PKG/info/vmrp_libretro.info"
cp -f "$PROJECT_ROOT/artifacts/cores/nano_j2me_libretro.info" "$PKG/info/nano_j2me_libretro.info"
BASE_BAR="$OUT/releases/stock/RetroArch-1_3_6_3-ES2.bar"
[ -f "$BASE_BAR" ] || { echo "missing stock base BAR: $BASE_BAR" >&2; exit 1; }
python3 "$HERE/repack-bar-frontend.py" \
    --base "$BASE_BAR" \
    --frontend "$OUT/cores/RetroArch" \
    --application-version "$BAR_VERSION" \
    --output "$PKG/step1-frontend.bar" >>"$OUT/logs/build-$TS/package.log" 2>&1
OUT_BAR="$OUT/releases/build-$TS/RetroArch-BB10-${BAR_VERSION}-ES2-${SAFE_VERSION}-${TS}.bar"
mkdir -p "$(dirname "$OUT_BAR")"
python3 "$HERE/repack-bar-136.py" \
    --cores "$PKG/cores" --info "$PKG/info" \
    --extra-info "$PROJECT_ROOT/config/info" \
    --font "$PROJECT_ROOT/artifacts/baselines/baseline-20261207/MHeiM.ttf" \
    --application-version "$BAR_VERSION" \
    "$PKG/step1-frontend.bar" "$OUT_BAR" >>"$OUT/logs/build-$TS/package.log" 2>&1
printf '    PASS package-bar -> %s\n' "$OUT_BAR"

echo "==> validate-bar"
if python3 "$HERE/validate-bar.py" "$OUT_BAR" \
    --expected-application-version "$BAR_VERSION" \
    --payload "native/RetroArch=$OUT/cores/RetroArch" \
    --payload "native/assets/cores/vmrp_libretro_qnx.so=$OUT/cores/vmrp_libretro_qnx.so" \
    --payload "native/assets/cores/nano_j2me_libretro_qnx.so=$OUT/cores/nano_j2me_libretro_qnx.so" \
    >"$OUT/logs/build-$TS/bar-validate.log" 2>&1; then
    printf '    PASS bar-metadata\n'
else
    echo "    FAIL bar-metadata" >&2; cat "$OUT/logs/build-$TS/bar-validate.log" >&2; exit 1
fi
if JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$TMPDIR" "$QNX_HOST/usr/bin/blackberry-barchecker" "$OUT_BAR" >"$OUT/logs/build-$TS/barchecker.log" 2>&1; then
    printf '    PASS barchecker\n'
else
    echo "    FAIL barchecker" >&2; cat "$OUT/logs/build-$TS/barchecker.log" >&2; exit 1
fi

TESTS_RESULT=NOT_RUN
TEST_LOG_REL=""
if [ "$MODE" = "release" ]; then
    echo "==> basic-tests"
    run basic-tests env BB10_TEST_BAR="$OUT_BAR" BB10_TEST_BAR_VERSION="$BAR_VERSION" BB10_TEST_PARTICIPATING="$PARTICIPATING" sh "$HERE/run-basic-tests.sh"
    TESTS_RESULT=PASS
    TEST_LOG_REL="out/logs/build-$TS/basic-tests.log"
fi

echo "==> manifest"
if [ -n "$TAG_OVERRIDE" ]; then
    run write-manifest python3 "$HERE/write-manifest.py" \
        --root "$PROJECT_ROOT" --out "$OUT" --timestamp "$TS" \
        --mode "$MODE" --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING" \
        --bar "$OUT_BAR" --bar-version "$BAR_VERSION" \
        --expected-version "$ROOT_VERSION" --tests-result "$TESTS_RESULT" \
        --test-log "$TEST_LOG_REL" --barchecker PASS
else
    run write-manifest python3 "$HERE/write-manifest.py" \
        --root "$PROJECT_ROOT" --out "$OUT" --timestamp "$TS" \
        --mode "$MODE" --participating "$PARTICIPATING" \
        --bar "$OUT_BAR" --bar-version "$BAR_VERSION" \
        --expected-version "$ROOT_VERSION" --tests-result "$TESTS_RESULT" \
        --test-log "$TEST_LOG_REL" --barchecker PASS
fi
printf '    VERSION %s\n' "$ROOT_VERSION"
printf '    BAR_VERSION %s\n' "$BAR_VERSION"
printf '    BAR %s\n' "$OUT_BAR"
) >"$LOG" 2>&1
_rc=$?
set -e
cat "$LOG"
exit "$_rc"
