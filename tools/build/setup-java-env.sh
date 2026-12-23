#!/bin/sh
# Verify the locked host JDK profile. JDK distributions are host-provided and
# are not downloaded or committed by this repository.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if sh "$HERE/check-java-env.sh"; then
    echo "Java environment ready (profile host-jdk-17: OpenJDK 17.0.21.1+2)."
    exit 0
fi
cat >&2 <<'MSG'
Java environment does not match the locked profile host-jdk-17.
Expected: Arch Linux OpenJDK 17.0.21.1+2 at /usr/lib/jvm/java-17-openjdk (override JAVA_HOME only with the identical version).
Recovery: install OpenJDK 17.0.21.1+2 host package, then rerun ./build.sh check.
MSG
exit 1
