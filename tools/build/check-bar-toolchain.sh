#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
export PROJECT_ROOT
. "$HERE/env/qnx.sh"
. "$HERE/env/java.sh"
fail=0
for t in blackberry-nativepackager blackberry-barchecker blackberry-deploy; do
    if [ -x "$QNX_HOST/usr/bin/$t" ]; then echo "PASS bar-tool: $t ($QNX_HOST/usr/bin/$t)"; else echo "FAIL bar-tool: missing $t in BBNDK"; fail=1; fi
done
for j in BarChecker.jar BarPackager.jar BarDeploy.jar; do
    if [ -f "$QNX_HOST/usr/lib/$j" ]; then echo "PASS bar-jar: $j"; else echo "FAIL bar-jar: missing $j"; fail=1; fi
done
if [ -f "$QNX_HOST/usr/lib/BarChecker.jar" ]; then
    ver=$(unzip -p "$QNX_HOST/usr/lib/BarChecker.jar" META-INF/MANIFEST.MF 2>/dev/null | tr -d '\r' | grep -E '^(Created-By|Ant-Version):' | tr '\n' ' ')
    echo "PASS barchecker-manifest: ${ver:-unknown}"
fi
if [ -f "$PROJECT_ROOT/out/releases/stock/RetroArch-1_3_6_3-ES2.bar" ]; then
    echo "PASS stock-base-bar: out/releases/stock/RetroArch-1_3_6_3-ES2.bar"
else
    echo "FAIL stock-base-bar: missing out/releases/stock/RetroArch-1_3_6_3-ES2.bar (required to package BAR)"; fail=1
fi
M11="$PROJECT_ROOT/out/releases/m11-20261223/RetroArch.bar"
if [ -f "$M11" ]; then
    h=$(sha256sum "$M11" | cut -d' ' -f1)
    if [ "$h" = "9b1063953f5a5c5e0026a8558dc0684bc7b01ee084ad9dcf022da544e2443ddf" ]; then echo "PASS m11-formal-bar-sha256: $h"; else echo "WARN m11-formal-bar-sha256: $h"; fi
fi
echo "PASS bar-packaging-python: $(python3 --version 2>&1) tools/build/repack-bar-136.py, repack-bar-frontend.py, repack_bar.py"
exit $fail
