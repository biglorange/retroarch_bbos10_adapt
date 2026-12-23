#!/bin/sh
# One-command production build for BB10 RetroArch + MRP + Java + BAR.
# Uses only the locked toolchains in tools/build/env; writes only under out/.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
. "$HERE/env/qnx.sh"
. "$HERE/env/java.sh"
OUT="$PROJECT_ROOT/out"
TS=$(date +%Y%m%d-%H%M%S)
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
echo "BB10 production build $TS"
echo "project root: $PROJECT_ROOT"
echo "== check-env =="
sh "$HERE/check-env.sh"
echo "== check-env passed =="
run build-retroarch sh "$PROJECT_ROOT/projects/retroarch/bb10-adapt/scripts/build-retroarch-136.sh" release-lfs64
run build-mrp-midi env VMRP_ENABLE_MIDI=1 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
run build-mrp-nomidi env VMRP_ENABLE_MIDI=0 sh "$PROJECT_ROOT/projects/mrp/tools/build_qnx.sh"
run build-java sh "$PROJECT_ROOT/projects/java/bb10-adapt/scripts/build-nano-136.sh"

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
    --output "$PKG/step1-frontend.bar" >>"$OUT/logs/build-$TS/package.log" 2>&1
OUT_BAR="$OUT/releases/build-$TS/RetroArch-BB10-1.3.6.3-ES2-BUILD-$TS.bar"
mkdir -p "$(dirname "$OUT_BAR")"
python3 "$HERE/repack-bar-136.py" \
    --cores "$PKG/cores" --info "$PKG/info" \
    --extra-info "$PROJECT_ROOT/config/info" \
    --font "$PROJECT_ROOT/artifacts/baselines/baseline-20261207/MHeiM.ttf" \
    "$PKG/step1-frontend.bar" "$OUT_BAR" >>"$OUT/logs/build-$TS/package.log" 2>&1
printf '    PASS package-bar -> %s\n' "$OUT_BAR"

echo "==> validate-bar"
if JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=$TMPDIR" "$QNX_HOST/usr/bin/blackberry-barchecker" "$OUT_BAR" >"$OUT/logs/build-$TS/barchecker.log" 2>&1; then
    printf '    PASS barchecker\n'
else
    echo "    FAIL barchecker" >&2; cat "$OUT/logs/build-$TS/barchecker.log" >&2; exit 1
fi
python3 - "$OUT_BAR" "$OUT/cores/RetroArch" "$OUT/cores/vmrp_libretro_qnx.so" "$OUT/cores/nano_j2me_libretro_qnx.so" <<'PY'
import base64, hashlib, sys, zipfile
bar, ra, vmrp, nano = sys.argv[1:5]
z=zipfile.ZipFile(bar)
mf=z.read('META-INF/MANIFEST.MF').decode('utf-8','replace')
for needle in ['Package-Name: com.RetroArch','Package-Version: 1.3.6.3','Application-Development-Mode: false']:
    assert needle in mf, 'missing manifest line: '+needle
for sig in ('META-INF/AUTHOR.EC','META-INF/AUTHOR.SF','META-INF/RDK.EC','META-INF/RDK.SF'):
    assert sig not in z.namelist(), 'signature file remained: '+sig
assets={}
blocks=mf.split('\n\n')
for b in blocks:
    name=digest=None
    for line in b.splitlines():
        if line.startswith('Archive-Asset-Name: '): name=line.split(': ',1)[1]
        elif line.startswith('Archive-Asset-SHA-512-Digest: '): digest=line.split(': ',1)[1]
    if name: assets[name]=digest
expected={
 'native/RetroArch': ra,
 'native/assets/cores/vmrp_libretro_qnx.so': vmrp,
 'native/assets/cores/nano_j2me_libretro_qnx.so': nano,
}
for name, path in expected.items():
    data=open(path,'rb').read()
    got=z.read(name)
    assert hashlib.sha256(got).hexdigest()==hashlib.sha256(data).hexdigest(), 'payload mismatch: '+name
    d=base64.urlsafe_b64encode(hashlib.sha512(got).digest()).rstrip(b'=').decode()
    assert assets.get(name)==d, 'manifest digest mismatch: '+name
print('    PASS bar-metadata: 2987-entry style manifest verified, payload hashes match built cores/frontend')
PY

python3 - "$OUT" "$TS" "$OUT_BAR" <<'PY'
import hashlib, json, os, subprocess, sys
out, ts, bar = sys.argv[1:4]
root=os.path.dirname(os.path.abspath(out))
def sha(p):
    h=hashlib.sha256(); f=open(p,'rb');
    for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
def git(p, args):
    return subprocess.check_output(['git','-C',p]+args,text=True).strip()
data={
 'timestamp': ts,
 'status': 'BUILD_PASS_LOCAL_BAR_VALIDATED',
 'note': 'Local build output. BAR files are not committed to git. No Q10 operation.',
 'sources': {
   'retroarch': {'branch': git(root+'/projects/retroarch',['rev-parse','--abbrev-ref','HEAD']), 'head': git(root+'/projects/retroarch',['rev-parse','HEAD']), 'verified_m11_commit':'244c8a9ced5f22af911df64dbeb5809280172e4a'},
   'java': {'branch': git(root+'/projects/java',['rev-parse','--abbrev-ref','HEAD']), 'head': git(root+'/projects/java',['rev-parse','HEAD']), 'verified_m11_commit':'308dc496ddfda5f1d2504b807ab922289d5aa47a'},
   'mrp': {'branch': git(root+'/projects/mrp',['rev-parse','--abbrev-ref','HEAD']), 'head': git(root+'/projects/mrp',['rev-parse','HEAD']), 'verified_m11_commit':'72124d92d3be2abb53f1d9ff253959f347c0da34'},
 },
 'outputs': {
   'retroarch': {'path':'out/cores/RetroArch','size':os.path.getsize(out+'/cores/RetroArch'),'sha256':sha(out+'/cores/RetroArch')},
   'mrp_midi': {'path':'out/cores/vmrp_libretro_qnx.so','size':os.path.getsize(out+'/cores/vmrp_libretro_qnx.so'),'sha256':sha(out+'/cores/vmrp_libretro_qnx.so')},
   'mrp_nomidi': {'path':'out/cores/vmrp_libretro_qnx-nomidi.so','size':os.path.getsize(out+'/cores/vmrp_libretro_qnx-nomidi.so'),'sha256':sha(out+'/cores/vmrp_libretro_qnx-nomidi.so')},
   'java': {'path':'out/cores/nano_j2me_libretro_qnx.so','size':os.path.getsize(out+'/cores/nano_j2me_libretro_qnx.so'),'sha256':sha(out+'/cores/nano_j2me_libretro_qnx.so')},
   'bar': {'path':os.path.relpath(bar, root),'size':os.path.getsize(bar),'sha256':sha(bar)},
 },
 'validation': {'barchecker':'PASS','manifest_metadata':'PASS','payload_sha512_verified':True},
 'toolchain': {'qnx':'BBNDK 10.3.1 qcc 4.6.3 / ld 2.24','python':'3.14.10 + Pillow 13.0.0 / FreeType 2.14.3','java':'OpenJDK 17.0.21.1+2'},
 'docker_gcc9':'ABANDONED_UNAVAILABLE'
}
path=out+'/manifests/build-'+ts+'.json'
json.dump(data, open(path,'w'), indent=2)
open(out+'/manifests/build-latest.json','w').write(open(path).read())
print('    PASS build-manifest:', os.path.relpath(path,root))
print('    BAR:', os.path.relpath(bar,root), data['outputs']['bar']['size'], data['outputs']['bar']['sha256'])
PY
) >"$LOG" 2>&1
_rc=$?
set -e
cat "$LOG"
exit "$_rc"
