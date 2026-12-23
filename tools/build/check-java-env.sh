#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
PROJECT_ROOT="$PROJECT_ROOT" . "$HERE/env/java.sh"
fail=0
echo "java_home: $JAVA_HOME"
if [ ! -x "$JAVA_HOME/bin/java" ] || [ ! -x "$JAVA_HOME/bin/javac" ]; then
    echo "FAIL java-jdk: expected JDK 17.0.21.1+2 at $JAVA_HOME (missing java/javac)"
    fail=1
fi
jv=$("$JAVA_HOME/bin/java" -version 2>&1 | head -1 || true)
case "$jv" in
  *'17.0.21.1'*) echo "PASS java: $jv" ;;
  *) echo "FAIL java: expected OpenJDK 17.0.21.1+2, actual: $jv"; fail=1 ;;
esac
jr=$("$JAVA_HOME/bin/java" -XshowSettings:properties -version 2>&1 | awk -F'= ' '/java.runtime.version/{print $2; exit}' || true)
if [ "$jr" = "17.0.21.1+2" ]; then echo "PASS java-runtime-build: $jr"; else echo "FAIL java-runtime-build: expected 17.0.21.1+2, actual ${jr:-unavailable}"; fail=1; fi
jc=$("$JAVA_HOME/bin/javac" -version 2>&1 | head -1 || true)
case "$jc" in
  *'javac 17.0.21.1'*) echo "PASS javac: $jc" ;;
  *) echo "FAIL javac: expected javac 17.0.21.1, actual: $jc"; fail=1 ;;
esac
G="$PROJECT_ROOT/toolchain/gradle/gradle-7.6.6/bin/gradle"
if [ -x "$G" ]; then echo "PASS gradle-optional: 7.6.6 ($G)"; else echo "INFO gradle-optional: not present (not required for build)"; fi
J8="${JAVA8_LEGACY_HOME:-/usr/lib/jvm/java-8-openjdk}/jre/bin/java"
if [ -x "$J8" ]; then echo "INFO java8-legacy-optional: $("$J8" -version 2>&1 | head -1)"; else echo "INFO java8-legacy-optional: missing (only needed for legacy TLSv1 BarDeploy sideload)"; fi
exit $fail
