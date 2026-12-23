#!/usr/bin/env bash
# Build the two controlled MIDP font fixtures into fixtures/*.jar.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
E="$ROOT/ra136-adapt/experiments/java-font"
STUBS="$ROOT/ra136-adapt/work/src/nano-j2me-src/build/midp-stubs/classes"
build_one() { # class mainjar mainclass
  local src="$1" out="$2" cls="$3" work
  work="$(mktemp -d /tmp/opencode/nj-font-fixture.XXXXXX)"
  mkdir -p "$work/classes/META-INF"
  javac --release 8 -nowarn -classpath "$STUBS" -d "$work/classes" "$src"
  printf 'Manifest-Version: 1.0\r\nMIDlet-Name: %s\r\nMIDlet-1: %s, , %s\r\n\r\n' \
    "$cls" "$cls" "$cls" > "$work/classes/META-INF/MANIFEST.MF"
  ( cd "$work/classes" && jar cfm "$out" META-INF/MANIFEST.MF *.class )
  rm -rf "$work"
}
build_one "$E/fixtures/FontMatrix.java" "$E/fixtures/fontmatrix.jar" FontMatrix
build_one "$ROOT/ra136-adapt/work/src/nano-j2me-src/tests/textdemo/TextDemo.java" \
         "$E/fixtures/textdemo.jar" TextDemo
echo "fixtures built"
