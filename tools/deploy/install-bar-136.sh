#!/bin/sh
# Install an explicitly supplied BB10 RetroArch release-mode BAR with BBNDK
# blackberry-deploy (BarDeploy).
#
# The 1.3.6 deploy service uses TLSv1 + TLS_RSA cipher suites.  Java 17/27
# reject them, so this helper runs the BBNDK tool with Java 8 and a security
# override.  The BBNDK tool is host-side; do not run it on the Q10.
#
# A BAR path is required.  There is no default BAR and no fallback to an old
# RC artifact.  The BAR manifest is validated for package identity and version
# before BarDeploy is invoked.
#
# Usage:
#   Q10_PASSWORD='device-password' \
#     tools/deploy/install-bar-136.sh <device-ip> <bar-file>
#
# Both arguments are required.  There is no default BAR and no fallback to an
# old RC artifact; the BAR manifest is validated before BarDeploy is called.
#
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PROJECT_ROOT=$(CDPATH= cd -- "$HERE/../.." && pwd)
BB="${QNX_SDP_ROOT:-$PROJECT_ROOT/toolchain/bbndk}/host_10_3_1_12/linux/x86"
JAVA8=${JAVA8:-/usr/lib/jvm/java-8-openjdk/jre/bin/java}

if [ "$#" -ne 2 ]; then
    echo "usage: $0 <device-ip> <bar-file> (exactly 2 arguments; BAR path is required)" >&2
    exit 2
fi

DEVICE=$1
BAR=$2
PASSWORD=${Q10_PASSWORD:-}

[ -n "$DEVICE" ] || { echo "device-ip is required" >&2; exit 2; }
[ -f "$BAR" ] && [ -r "$BAR" ] || { echo "BAR not found or unreadable: $BAR" >&2; exit 1; }
BAR_DIR=$(CDPATH= cd -- "$(dirname -- "$BAR")" && pwd) || {
    echo "cannot resolve BAR directory: $BAR" >&2
    exit 1
}
BAR="$BAR_DIR/$(basename -- "$BAR")"

command -v python3 >/dev/null 2>&1 || { echo "python3 is required to validate BAR metadata" >&2; exit 1; }
if ! python3 - "$BAR" <<'PY'
import sys
import zipfile

bar = sys.argv[1]
expected_package = {
    "package-name": ("Package-Name", "com.RetroArch"),
    "package-id": ("Package-Id", "gYABgCVlRf6IPt9rEjoC-3ISxas"),
    "package-version": ("Package-Version", "1.3.6.3"),
}
expected_application = {
    "application-version": ("Application-Version", "1.3.6.3"),
}
all_required = {}
all_required.update(expected_package)
all_required.update(expected_application)
try:
    with zipfile.ZipFile(bar) as z:
        raw_manifest = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
except Exception as exc:
    sys.stderr.write("invalid BAR archive or manifest: %s\n" % exc)
    raise SystemExit(1)

# Parse all JAR manifest sections.  Continuation lines start with one space
# and append to the previous logical attribute line.  Names are matched
# case-insensitively; required keys must be unique across all sections.
sections = []
current = []
for line in raw_manifest.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
    if line == "":
        if current:
            sections.append(current)
            current = []
        continue
    if line.startswith(" "):
        if not current:
            sys.stderr.write("BAR manifest parse failed: continuation without attribute\n")
            raise SystemExit(1)
        current[-1] += line[1:]
    else:
        current.append(line)
if current:
    sections.append(current)

bad = []
parsed_sections = []
for raw_lines in sections:
    attrs = {}
    for line in raw_lines:
        if ":" not in line:
            bad.append("malformed attribute")
            continue
        key, value = line.split(":", 1)
        lower = key.strip().lower()
        if not lower:
            bad.append("empty attribute name")
            continue
        if lower in attrs:
            bad.append("duplicate %s in section" % key.strip())
            continue
        attrs[lower] = value.strip()
    parsed_sections.append(attrs)

occurrences = {lower: [] for lower in all_required}
for idx, attrs in enumerate(parsed_sections):
    for lower in all_required:
        if lower in attrs:
            occurrences[lower].append((idx, attrs))

package_section_indexes = set()
application_section_indexes = set()
for lower, (display, want) in all_required.items():
    matches = occurrences[lower]
    if len(matches) != 1:
        bad.append("%s count=%d (expected 1)" % (display, len(matches)))
        continue
    idx, attrs = matches[0]
    if attrs.get(lower) != want:
        bad.append("%s=%r (expected %r)" % (display, attrs.get(lower), want))
    if lower in expected_package:
        package_section_indexes.add(idx)
        if attrs.get("package-type") != "application":
            bad.append("%s is not in Package-Type application section" % display)
        if "archive-asset-name" in attrs:
            bad.append("%s is inside an asset section" % display)
    else:
        application_section_indexes.add(idx)
        if "application-name" not in attrs and "application-id" not in attrs:
            bad.append("%s is not in an Application section" % display)
        if "archive-asset-name" in attrs:
            bad.append("%s is inside an asset section" % display)
if len(package_section_indexes) > 1:
    bad.append("Package identity fields are split across sections")
if len(application_section_indexes) > 1:
    bad.append("Application identity fields are split across sections")

if bad:
    sys.stderr.write("BAR identity/version validation failed: %s\n" % "; ".join(bad))
    raise SystemExit(1)
PY
then
    exit 1
fi

[ -n "$PASSWORD" ] || { echo "set Q10_PASSWORD to the Q10 device password" >&2; exit 1; }
[ -x "$JAVA8" ] || { echo "Java 8 not found: $JAVA8" >&2; exit 1; }
[ -f "$BB/usr/lib/BarDeploy.jar" ] || { echo "BarDeploy.jar not found under $BB" >&2; exit 1; }

JAVA_TOOL_OPTIONS="-Djava.security.properties=$HERE/java8-legacy.security -Djdk.tls.client.protocols=TLSv1 -Dhttps.protocols=TLSv1"
export JAVA_TOOL_OPTIONS

cd "$BB/usr/lib"
exec "$JAVA8" -Djava.awt.headless=true -Xmx512M \
    -jar BarDeploy.jar -installApp \
    -device "$DEVICE" -password "$PASSWORD" -package "$BAR"
