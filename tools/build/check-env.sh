#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
fail=0
section() { printf '\n== %s ==\n' "$1"; }

section "independent project repositories (informational; dirty/no-git does not gate)"
python3 - "$PROJECT_ROOT/projects/repositories.json" "$PROJECT_ROOT" <<'PY' || fail=1
import json, subprocess, sys, os
data=json.load(open(sys.argv[1])); root=sys.argv[2]
for item in [data['root']]+data['projects']:
    p=item['path']; full=os.path.join(root,p)
    if not os.path.isdir(os.path.join(full,'.git')):
        print(f"INFO project-git: {item['name']} no .git at {p} (allowed; build continues)")
        continue
    try:
        branch=subprocess.check_output(['git','-C',full,'rev-parse','--abbrev-ref','HEAD'],text=True).strip()
        head=subprocess.check_output(['git','-C',full,'rev-parse','HEAD'],text=True).strip()
        st=subprocess.run(['git','-C',full,'status','--porcelain'],capture_output=True,text=True).stdout.strip()
        tags=subprocess.run(['git','-C',full,'tag','--points-at','HEAD'],capture_output=True,text=True).stdout.strip().replace('\n',',')
        dirty='dirty' if st else 'clean'
        remote='configured' if item.get('remote_configured') else 'REMOTE_PENDING'
        print(f"INFO project-git: {item['name']} branch={branch} head={head[:12]} tags={tags or '-'} status={dirty} remote={remote}")
    except Exception as exc:
        print(f"INFO project-git: {item['name']} git-state unavailable ({type(exc).__name__})")
print("PASS project-git-check: informational only; dirty state and missing Git metadata are allowed")
PY
# root must not track project sources or gitlinks (skip cleanly when git is unavailable)
if command -v git >/dev/null 2>&1; then
    if git -C "$PROJECT_ROOT" ls-files projects | grep -vE '^projects/(README\.md|repositories\.json)$' >/dev/null; then
        echo "FAIL root-index: root tracks independent project files"; fail=1
    else
        echo "PASS root-index: projects/ only registers README.md and repositories.json"
    fi
    if git -C "$PROJECT_ROOT" ls-files -s | awk '$1=="160000"{print}' | grep -q .; then
        echo "FAIL root-index: unexpected gitlink entries"; fail=1
    else
        echo "PASS root-index: no gitlink entries"
    fi
else
    echo "INFO root-index: git unavailable; skipping git index checks (allowed)"
fi

section "host build tools"
for t in python3 make cmake ninja patch sha256sum tar zstd sed awk; do
    if command -v "$t" >/dev/null 2>&1; then echo "PASS host-tool: $t"; else echo "FAIL host-tool: missing $t"; fail=1; fi
done
echo "INFO host-versions: make $(make --version 2>/dev/null | head -1); cmake $(cmake --version 2>/dev/null | head -1); ninja $(ninja --version 2>/dev/null); gcc $(gcc --version 2>/dev/null | head -1); git $(git --version 2>/dev/null || echo unavailable)"
if command -v ctest >/dev/null 2>&1; then echo "PASS host-validation: ctest $(ctest --version 2>/dev/null | head -1)"; else echo "INFO host-validation: ctest absent"; fi
if command -v gcc >/dev/null 2>&1 && echo 'int main(void){return 0;}' | gcc -x c -fsanitize=address,undefined -o "$PROJECT_ROOT/out/tmp/check-asan-$$" - 2>/dev/null; then
    echo "PASS host-validation: gcc ASan/UBSan available (host tests only)"; rm -f "$PROJECT_ROOT/out/tmp/check-asan-$$"
else
    echo "INFO host-validation: ASan/UBSan probe unavailable"
fi

section "BB10/QNX LFS64 defaults and QNX lifecycle host gates (mandatory)"
if sh "$HERE/run-host-gates.sh"; then
    echo "PASS host-gates: LFS64 defaults + source selection + QNX lifecycle/ASan/UBSan"
else
    echo "FAIL host-gates: mandatory host regression/default gate failed"; fail=1
fi

section "FreeType Python venv"
sh "$HERE/check-freetype-env.sh" || fail=1

section "Java toolchain"
sh "$HERE/check-java-env.sh" || fail=1

section "QNX / QCC toolchain"
sh "$HERE/check-qnx-env.sh" || fail=1

section "BAR packaging toolchain"
sh "$HERE/check-bar-toolchain.sh" || fail=1

section "deploy tools"
sh "$HERE/check-deploy-tools.sh" || fail=1

section "native dependencies and resources"
for f in modules/midi-synth/src/midi_player.c modules/midi-synth/include/midi_player.h modules/midi-synth/Makefile projects/mrp/Makefile.qnx.native projects/java/CMakeLists.txt projects/retroarch/griffin/griffin.c config/info/fceu_next_libretro.info artifacts/cores/vmrp_libretro.info artifacts/cores/nano_j2me_libretro.info artifacts/cores/vmrp_libretro_qnx.so artifacts/cores/nano_j2me_libretro_qnx.so artifacts/baselines/baseline-20261207/MHeiM.ttf; do
    if [ -e "$PROJECT_ROOT/$f" ]; then echo "PASS native-dependency: $f"; else echo "FAIL native-dependency: missing $f"; fail=1; fi
done

section "abandoned / research toolchains"
echo "INFO docker-gcc9: ABANDONED_UNAVAILABLE (disabled; not checked, not initialized, not built)"
if [ -f "$PROJECT_ROOT/tools/build/env/toolchain-manifest.json" ]; then
    python3 - "$PROJECT_ROOT/tools/build/env/toolchain-manifest.json" "$PROJECT_ROOT/tools/build/env/qnx-toolchain.json" "$PROJECT_ROOT/tools/build/env/java-toolchain.json" <<'PY' || fail=1
import json, sys
m=json.load(open(sys.argv[1])); q=json.load(open(sys.argv[2])); j=json.load(open(sys.argv[3]))
g=[t for t in m['tools'] if t.get('name')=='docker-gcc9']
assert g and g[0]['status']=='ABANDONED_UNAVAILABLE' and g[0]['enabled'] is False and g[0]['revisit'] is False
print('PASS toolchain-manifest: valid JSON,', len(m['tools']), 'entries, docker-gcc9=ABANDONED_UNAVAILABLE')
print('PASS qnx-toolchain:', q['compiler']['gcc_version'], q['linker']['version'])
print('PASS java-toolchain:', j['profiles']['host-jdk-17']['version'])
PY
else
    echo "FAIL toolchain-manifest: missing tools/build/env/toolchain-manifest.json"; fail=1
fi
if [ -d "$PROJECT_ROOT/projects/nanocoat" ] && [ -d "$PROJECT_ROOT/projects/nanocoat/.git" ]; then echo "PASS nanocoat-project: independent Git repository present"; else echo "FAIL nanocoat-project: missing projects/nanocoat"; fail=1; fi

section "summary"
if [ "$fail" -eq 0 ]; then echo "ENV_CHECK=PASS"; else echo "ENV_CHECK=FAIL"; fi
exit $fail
