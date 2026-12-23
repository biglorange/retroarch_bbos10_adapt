#!/bin/sh
# Root one-command entrypoint for BB10 project maintenance/build.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cmd=${1:-check}
case "$cmd" in
  check) exec sh "$HERE/tools/build/check-env.sh" ;;
  setup) exec sh "$HERE/tools/build/setup-env.sh" ;;
  build) exec sh "$HERE/tools/build/build-all.sh" ;;
  all) sh "$HERE/tools/build/setup-env.sh" && exec sh "$HERE/tools/build/build-all.sh" ;;
  *) echo "usage: $0 {check|setup|build|all}" >&2; exit 2 ;;
esac
