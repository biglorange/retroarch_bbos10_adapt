#!/bin/sh
# Install the ra136 BAR with the BBNDK blackberry-deploy tool.
#
# The 1.3.6 deploy service uses TLSv1 + TLS_RSA cipher suites.  Java 17/27
# reject them, so this helper runs the BBNDK tool with Java 8 and a security
# override.  The BBNDK tool is host-side; do not run it on the Q10.
#
# Usage:
#   Q10_PASSWORD='device-password' \
#     ./scripts/install-bar-136.sh [device-ip] [bar-file]
#
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
BB="${QNX_SDP_ROOT:-$PROJECT_ROOT/toolchain/bbndk}/host_10_3_1_12/linux/x86"
JAVA8=${JAVA8:-/usr/lib/jvm/java-8-openjdk/jre/bin/java}
BAR=${2:-$PROJECT_ROOT/out/releases/rc-20261207/RetroArch-1_3_6_3-ES2-ra136-20261207.bar}
DEVICE=${1:-${Q10_HOST:-}}
PASSWORD=${Q10_PASSWORD:-}

[ -n "$PASSWORD" ] || { echo "set Q10_PASSWORD to the Q10 device password" >&2; exit 1; }
[ -x "$JAVA8" ] || { echo "Java 8 not found: $JAVA8" >&2; exit 1; }
[ -f "$BAR" ] || { echo "BAR not found: $BAR" >&2; exit 1; }
[ -f "$BB/usr/lib/BarDeploy.jar" ] || { echo "BarDeploy.jar not found under $BB" >&2; exit 1; }

JAVA_TOOL_OPTIONS="-Djava.security.properties=$HERE/java8-legacy.security -Djdk.tls.client.protocols=TLSv1 -Dhttps.protocols=TLSv1"
export JAVA_TOOL_OPTIONS

cd "$BB/usr/lib"
exec "$JAVA8" -Djava.awt.headless=true -Xmx512M \
    -jar BarDeploy.jar -installApp \
    -device "$DEVICE" -password "$PASSWORD" -package "$BAR"
