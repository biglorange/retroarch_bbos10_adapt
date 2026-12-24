#!/bin/sh
# One-command BB10 build for RetroArch + MRP (MIDI/no-MIDI) + Java + NanoCoat + BAR.
# Builds the CURRENT source checkouts; fixed commits/branches/clean trees never gate.
# Usage:
#   build-all.sh [--release [--tag TAG]]
#                [--java-source DIR] [--mrp-source DIR] [--retroarch-source DIR]
#                [--retroarch-variant release|release-lfs64|off64|off32]
#                [--output-dir DIR] [--artifact-label LABEL] [--dry-run]
#   default: development build using current projects/* checkouts/tag at HEAD
#   --release: require a tag at current root HEAD (or explicit --tag pointing to it);
#              dirty working trees are allowed and marked with -dirty; runs basic tests.
#   explicit source/output options: validate/use the named worktrees and write
#              build output/evidence under --output-dir (defaults stay unchanged).
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
. "$HERE/env/qnx.sh"
. "$HERE/env/java.sh"
TS=$(date +%Y%m%d-%H%M%S)
MODE=build
TAG_OVERRIDE=""
JAVA_SOURCE_ARG=""
MRP_SOURCE_ARG=""
RETROARCH_SOURCE_ARG=""
OUTPUT_DIR_ARG=""
RETROARCH_VARIANT_ARG=""
ARTIFACT_LABEL=""
DRY_RUN=0
CUSTOM_SELECTION=0
usage() {
    echo "usage: $0 [--release [--tag TAG]] [--java-source DIR] [--mrp-source DIR] [--retroarch-source DIR] [--retroarch-variant release|release-lfs64|off64|off32] [--output-dir DIR] [--artifact-label LABEL] [--dry-run]" >&2
}
while [ $# -gt 0 ]; do
    case "$1" in
        --release)
            MODE=release; shift ;;
        --tag)
            [ $# -ge 2 ] || { usage; exit 2; }
            TAG_OVERRIDE="$2"; shift 2 ;;
        --java-source)
            [ $# -ge 2 ] || { usage; exit 2; }
            JAVA_SOURCE_ARG="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --mrp-source)
            [ $# -ge 2 ] || { usage; exit 2; }
            MRP_SOURCE_ARG="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --retroarch-source)
            [ $# -ge 2 ] || { usage; exit 2; }
            RETROARCH_SOURCE_ARG="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --retroarch-variant)
            [ $# -ge 2 ] || { usage; exit 2; }
            RETROARCH_VARIANT_ARG="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --output-dir)
            [ $# -ge 2 ] || { usage; exit 2; }
            OUTPUT_DIR_ARG="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --artifact-label)
            [ $# -ge 2 ] || { usage; exit 2; }
            ARTIFACT_LABEL="$2"; CUSTOM_SELECTION=1; shift 2 ;;
        --dry-run)
            DRY_RUN=1; CUSTOM_SELECTION=1; shift ;;
        *)
            usage; exit 2 ;;
    esac
done
if [ "$MODE" != "release" ] && [ -n "$TAG_OVERRIDE" ]; then
    echo "error: --tag is only valid with --release" >&2
    exit 2
fi
JAVA_SOURCE=${JAVA_SOURCE_ARG:-$PROJECT_ROOT/projects/java}
MRP_SOURCE=${MRP_SOURCE_ARG:-$PROJECT_ROOT/projects/mrp}
RETROARCH_SOURCE=${RETROARCH_SOURCE_ARG:-$PROJECT_ROOT/projects/retroarch}
RETROARCH_VARIANT=${RETROARCH_VARIANT_ARG:-release}
if [ -n "$OUTPUT_DIR_ARG" ]; then
    OUT="$OUTPUT_DIR_ARG"
else
    OUT="$PROJECT_ROOT/out"
fi
case "$RETROARCH_VARIANT" in
    release|release-lfs64|off64|off32) ;;
    *) echo "error: unsupported --retroarch-variant: $RETROARCH_VARIANT (expected release|release-lfs64|off64|off32)" >&2; exit 2 ;;
esac
if [ "$RETROARCH_VARIANT" = "off32" ]; then
    echo "error: diagnostic no-LFS64 variant off32 is not allowed in normal BB10 Release/BAR builds" >&2
    echo "       build-retroarch-136.sh off32/--no-lfs64 remains available for isolated diagnostics only" >&2
    exit 2
fi

if [ "$CUSTOM_SELECTION" = "1" ]; then
    if [ "$DRY_RUN" = "1" ]; then
        python3 "$HERE/select-sources.py"             --root "$PROJECT_ROOT"             --java-source "$JAVA_SOURCE" --mrp-source "$MRP_SOURCE"             --retroarch-source "$RETROARCH_SOURCE"             --retroarch-variant "$RETROARCH_VARIANT"             --output-dir "$OUT" --format json
        exit $?
    fi
    SELECTED_SH=$(python3 "$HERE/select-sources.py"         --root "$PROJECT_ROOT"         --java-source "$JAVA_SOURCE" --mrp-source "$MRP_SOURCE"         --retroarch-source "$RETROARCH_SOURCE"         --retroarch-variant "$RETROARCH_VARIANT"         --output-dir "$OUT" --format sh)
    eval "$SELECTED_SH"
    JAVA_SOURCE=$BB10_SELECTED_JAVA_SOURCE
    MRP_SOURCE=$BB10_SELECTED_MRP_SOURCE
    RETROARCH_SOURCE=$BB10_SELECTED_RETROARCH_SOURCE
    RETROARCH_VARIANT=$BB10_SELECTED_RETROARCH_VARIANT
    OUT=$BB10_SELECTED_OUTPUT_DIR
    if [ "$BB10_SELECTED_RELEASE_ELIGIBLE" != "1" ] || [ "$BB10_SELECTED_LFS64_ENABLED" != "1" ]; then
        echo "error: selected diagnostic no-LFS64 build is not release/BAR eligible" >&2
        exit 2
    fi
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

ss() {
    if [ "$CUSTOM_SELECTION" = "1" ]; then
        python3 "$HERE/source-state.py" "$@" \
            --source "retroarch=$RETROARCH_SOURCE" \
            --source "java=$JAVA_SOURCE" \
            --source "mrp=$MRP_SOURCE"
    else
        python3 "$HERE/source-state.py" "$@"
    fi
}

# Resolve aggregate version/tag before building. Git metadata is informational
# for normal builds; release requires one valid tag pointing at current HEAD
# (multiple tags require explicit --tag). Dirty state never blocks; it is
# reflected in the composite -dirty suffix.
if [ "$MODE" = "release" ]; then
    if [ -n "$TAG_OVERRIDE" ]; then
        ROOT_VERSION=$(ss version --repo "$PROJECT_ROOT" --release --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING")
        BAR_VERSION=$(ss bar-version --repo "$PROJECT_ROOT" --release --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING")
    else
        ROOT_VERSION=$(ss version --repo "$PROJECT_ROOT" --release --participating "$PARTICIPATING")
        BAR_VERSION=$(ss bar-version --repo "$PROJECT_ROOT" --release --participating "$PARTICIPATING")
    fi
else
    ROOT_VERSION=$(ss version --repo "$PROJECT_ROOT" --participating "$PARTICIPATING")
    BAR_VERSION=$(ss bar-version --repo "$PROJECT_ROOT" --participating "$PARTICIPATING")
fi
SAFE_VERSION=$(printf '%s' "$ROOT_VERSION" | tr -c 'A-Za-z0-9._+-' '_')
export BB10_VERSION="$ROOT_VERSION"
export BB10_BAR_VERSION="$BAR_VERSION"

mkdir -p "$OUT/cores" "$OUT/releases" "$OUT/manifests" "$OUT/logs" "$OUT/tmp" "$OUT/archive"
mkdir -p "$OUT/logs/build-$TS"
if [ "$CUSTOM_SELECTION" = "1" ]; then
    OUT=$(CDPATH= cd -- "$OUT" && pwd)
    python3 "$HERE/select-sources.py"         --root "$PROJECT_ROOT"         --java-source "$JAVA_SOURCE" --mrp-source "$MRP_SOURCE" \
        --retroarch-source "$RETROARCH_SOURCE" \
        --retroarch-variant "$RETROARCH_VARIANT" \
        --output-dir "$OUT" --output "$OUT/build-sources.json" --format json >/dev/null
fi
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
if [ "$CUSTOM_SELECTION" = "1" ]; then
    echo "retroarch source: $RETROARCH_SOURCE (variant=$RETROARCH_VARIANT lfs64_enabled=$BB10_SELECTED_LFS64_ENABLED extra_cflags=$BB10_SELECTED_EXTRA_CFLAGS)"
    echo "java source: $JAVA_SOURCE"
    echo "mrp source: $MRP_SOURCE"
    echo "output dir: $OUT"
fi
export BB10_RETROARCH_SOURCE="$RETROARCH_SOURCE"
echo "== check-env =="
sh "$HERE/check-env.sh"
echo "== check-env passed =="
if has_project retroarch; then
    if [ "$CUSTOM_SELECTION" = "1" ]; then
        run build-retroarch sh "$HERE/build-retroarch-qnx.sh" "$RETROARCH_VARIANT" --src "$RETROARCH_SOURCE" --out-root "$OUT"
    else
        run build-retroarch sh "$PROJECT_ROOT/projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh" release
    fi
else
    echo "==> build-retroarch (skipped: not in participating projects)"
fi
if has_project mrp; then
    if [ "$CUSTOM_SELECTION" = "1" ]; then
        run build-mrp-midi sh "$HERE/build-mrp-qnx.sh" --src "$MRP_SOURCE" --out-root "$OUT" --midi 1
        run build-mrp-nomidi sh "$HERE/build-mrp-qnx.sh" --src "$MRP_SOURCE" --out-root "$OUT" --midi 0
    else
        run build-mrp-midi env VMRP_ENABLE_MIDI=1 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
        run build-mrp-nomidi env VMRP_ENABLE_MIDI=0 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
    fi
else
    echo "==> build-mrp (skipped: not in participating projects)"
fi
if has_project java; then
    if [ "$CUSTOM_SELECTION" = "1" ]; then
        run build-java env SRC="$JAVA_SOURCE" OUT_ROOT="$OUT" sh "$PROJECT_ROOT/projects/java/bb10-adapt/scripts/build-nano-136.sh"
    else
        run build-java sh "$PROJECT_ROOT/projects/java/bb10-adapt/scripts/build-nano-136.sh"
    fi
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
[ -f "$BASE_BAR" ] || BASE_BAR="$PROJECT_ROOT/out/releases/stock/RetroArch-1_3_6_3-ES2.bar"
[ -f "$BASE_BAR" ] || { echo "missing stock base BAR: $BASE_BAR" >&2; exit 1; }
python3 "$HERE/repack-bar-frontend.py" \
    --base "$BASE_BAR" \
    --frontend "$OUT/cores/RetroArch" \
    --application-version "$BAR_VERSION" \
    --output "$PKG/step1-frontend.bar" >>"$OUT/logs/build-$TS/package.log" 2>&1
LABEL_SUFFIX=""
if [ -n "$ARTIFACT_LABEL" ]; then
    SAFE_LABEL=$(printf '%s' "$ARTIFACT_LABEL" | tr -c 'A-Za-z0-9._-' '_')
    LABEL_SUFFIX="-$SAFE_LABEL"
    {
        echo "artifact_label=$ARTIFACT_LABEL"
        echo "NOT_OFFICIAL_RELEASE"
        echo "NOT_FOR_DISTRIBUTION"
        echo "build_timestamp=$TS"
    } > "$OUT/TEST-IDENTITY.txt"
fi
OUT_BAR="$OUT/releases/build-$TS/RetroArch-BB10-${BAR_VERSION}-ES2-${SAFE_VERSION}-${TS}${LABEL_SUFFIX}.bar"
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
    run basic-tests env BB10_TEST_OUTPUT_DIR="$OUT" BB10_TEST_LFS64_ENABLED=1 BB10_TEST_BAR="$OUT_BAR" BB10_TEST_BAR_VERSION="$BAR_VERSION" BB10_TEST_PARTICIPATING="$PARTICIPATING" BB10_TEST_RETROARCH_SOURCE="$RETROARCH_SOURCE" sh "$HERE/run-basic-tests.sh"
    TESTS_RESULT=PASS
    case "$OUT" in
        "$PROJECT_ROOT"/*) TEST_LOG_REL="${OUT#"$PROJECT_ROOT"/}/logs/build-$TS/basic-tests.log" ;;
        *) TEST_LOG_REL="$OUT/logs/build-$TS/basic-tests.log" ;;
    esac
fi

echo "==> manifest"
if [ "$CUSTOM_SELECTION" = "1" ]; then
    if [ -n "$TAG_OVERRIDE" ]; then
        run write-manifest python3 "$HERE/write-manifest.py" \
            --root "$PROJECT_ROOT" --out "$OUT" --timestamp "$TS" \
            --mode "$MODE" --tag "$TAG_OVERRIDE" --participating "$PARTICIPATING" \
            --bar "$OUT_BAR" --bar-version "$BAR_VERSION" \
            --expected-version "$ROOT_VERSION" --tests-result "$TESTS_RESULT" \
            --test-log "$TEST_LOG_REL" --barchecker PASS \
            --source "retroarch=$RETROARCH_SOURCE" --source "java=$JAVA_SOURCE" --source "mrp=$MRP_SOURCE" \
            --retroarch-variant "$RETROARCH_VARIANT"
    else
        run write-manifest python3 "$HERE/write-manifest.py" \
            --root "$PROJECT_ROOT" --out "$OUT" --timestamp "$TS" \
            --mode "$MODE" --participating "$PARTICIPATING" \
            --bar "$OUT_BAR" --bar-version "$BAR_VERSION" \
            --expected-version "$ROOT_VERSION" --tests-result "$TESTS_RESULT" \
            --test-log "$TEST_LOG_REL" --barchecker PASS \
            --source "retroarch=$RETROARCH_SOURCE" --source "java=$JAVA_SOURCE" --source "mrp=$MRP_SOURCE" \
            --retroarch-variant "$RETROARCH_VARIANT"
    fi
elif [ -n "$TAG_OVERRIDE" ]; then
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
