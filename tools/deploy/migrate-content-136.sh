#!/bin/sh
# Copy SD-card MRP/J2ME content into qnx6 internal storage.
#
# Why: RetroArch 1.3.6.3-ES2 and the two cores use 32-bit readdir().  On the
# FAT32 SD card some directories (Mrp/J2ME/Java) have child inode/offset
# values that overflow that ABI, so readdir() returns only "."/".." and the
# file browser shows "No Items".  The same directories copied to qnx6 list
# correctly with 32-bit readdir().
#
# Default is read-only.  --apply copies (does not delete the SD originals).
#
# Usage:
#   ./migrate-content-136.sh --check
#   ./migrate-content-136.sh --apply
#
# Environment overrides:
#   Q10_HOST, Q10_USER, Q10_KEY, Q10_HOSTKEY
#   Q10_SD_ROMS   (default /accounts/1000/removable/sdcard/ROMS)
#   Q10_CONTENT   (default /accounts/1000/shared/misc/retroarch/content)
#
set -eu

HOST="${Q10_HOST:-}"
USER="${Q10_USER:-root}"
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
KEY="${Q10_KEY:-$PROJECT_ROOT/q10-root/keys/id_rsa.ppk}"
HOSTKEY="${Q10_HOSTKEY:-SHA256:OiFtjdurVikFuGGihdplNqdJhjxvKFQSNNigSVB0szU}"
SRC="${Q10_SD_ROMS:-/accounts/1000/removable/sdcard/ROMS}"
DST="${Q10_CONTENT:-/accounts/1000/shared/misc/retroarch/content}"

die() { echo "migrate-content-136: $*" >&2; exit 1; }
remote() { plink -ssh -batch -hostkey "$HOSTKEY" -i "$KEY" "$USER@$HOST" "$@"; }

need_tools() {
    command -v plink >/dev/null 2>&1 || die "plink not found"
    [ -f "$KEY" ] || die "SSH key not found: $KEY"
}

do_check() {
    need_tools
    remote "
        echo 'source: $SRC'
        ls -ld '$SRC/Mrp' '$SRC/J2ME' '$SRC/Java' 2>&1 || true
        echo 'destination: $DST'
        ls -ld '$DST' '$DST/Mrp' '$DST/J2ME' '$DST/Java' 2>&1 || true
        echo 'sizes (KiB):'
        du -sk '$SRC/Mrp' '$SRC/J2ME' '$SRC/Java' 2>/dev/null || true
        echo 'free (KiB):'
        df -k /accounts/1000/shared | tail -1
    "
}

do_apply() {
    need_tools
    remote "
        set -e
        mkdir -p '$DST/Mrp' '$DST/J2ME' '$DST/Java'
        cp -R '$SRC/Mrp/.'  '$DST/Mrp/'
        cp -R '$SRC/J2ME/.' '$DST/J2ME/'
        cp -R '$SRC/Java/.' '$DST/Java/'
        chown -R 1000:1000 '$DST/Mrp' '$DST/J2ME' '$DST/Java'
        chmod -R a+rX '$DST/Mrp' '$DST/J2ME' '$DST/Java'
        echo 'copied to $DST'
        du -sk '$DST/Mrp' '$DST/J2ME' '$DST/Java'
    "
}

MODE=check
while [ $# -gt 0 ]; do
    case "$1" in
        --check) MODE=check ;;
        --apply) MODE=apply ;;
        -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) die "unknown argument: $1" ;;
    esac
    shift
done

case "$MODE" in
    check) do_check ;;
    apply) do_apply ;;
esac
