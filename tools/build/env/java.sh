#!/bin/sh
# Source-only Java profile helper. Requires PROJECT_ROOT to be set.
: "${PROJECT_ROOT:?PROJECT_ROOT must be set before sourcing tools/build/env/java.sh}"
JAVA_HOME_DEFAULT="/usr/lib/jvm/java-17-openjdk"
if [ -z "${JAVA_HOME:-}" ] || [ ! -x "$JAVA_HOME/bin/java" ]; then
    JAVA_HOME="$JAVA_HOME_DEFAULT"
fi
export JAVA_HOME
export PATH="$JAVA_HOME/bin:$PATH"
JAVA8_LEGACY_HOME="${JAVA8_LEGACY_HOME:-/usr/lib/jvm/java-8-openjdk}"
export JAVA8_LEGACY_HOME
