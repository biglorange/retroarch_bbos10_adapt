#!/bin/sh
# Initialize/check all non-system toolchain environments.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
sh "$HERE/setup-freetype-env.sh"
sh "$HERE/setup-java-env.sh"
sh "$HERE/check-qnx-env.sh"
