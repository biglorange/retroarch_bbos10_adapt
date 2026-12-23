#!/usr/bin/env python3
"""Validate a repacked BB10 RetroArch BAR (format, metadata, payloads, hashes)."""
import argparse
import base64
import hashlib
import sys
import zipfile


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bar")
    ap.add_argument("--payload", action="append", default=[],
                    help="NAME=LOCAL_FILE expected payload comparison")
    ap.add_argument("--expected-application-version", default="1.3.6.3",
                    help="expected numeric BAR Package-Version/Application-Version")
    args = ap.parse_args()

    try:
        z = zipfile.ZipFile(args.bar)
    except Exception as exc:
        sys.stderr.write("FAIL bar-open: %s\n" % exc)
        return 1
    names = set(z.namelist())
    mf = z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
    version = args.expected_application_version
    mf_lines = set(mf.splitlines())
    required = (
        "Package-Name: com.RetroArch",
        "Package-Id: gYABgCVlRf6IPt9rEjoC-3ISxas",
        "Package-Version: " + version,
        "Application-Version: " + version,
        "Application-Development-Mode: false",
    )
    for needle in required:
        if needle not in mf_lines:
            sys.stderr.write("FAIL bar-metadata: missing %r\n" % needle)
            return 1
    desc_name = "native/bar-descriptor.xml"
    if desc_name not in names:
        sys.stderr.write("FAIL bar-metadata: missing %s\n" % desc_name)
        return 1
    desc = z.read(desc_name).decode("utf-8", "replace")
    parts = version.split(".")
    if ("<versionNumber>%s</versionNumber>" % ".".join(parts[:3])) not in desc:
        sys.stderr.write("FAIL bar-metadata: descriptor versionNumber mismatch for %s\n" % version)
        return 1
    if ("<buildId>%s</buildId>" % parts[3]) not in desc:
        sys.stderr.write("FAIL bar-metadata: descriptor buildId mismatch for %s\n" % version)
        return 1
    for sig in ("META-INF/AUTHOR.EC", "META-INF/AUTHOR.SF",
                "META-INF/RDK.EC", "META-INF/RDK.SF"):
        if sig in names:
            sys.stderr.write("FAIL bar-metadata: signature file remained: %s\n" % sig)
            return 1

    assets = {}
    for block in mf.split("\n\n"):
        name = digest = None
        for line in block.splitlines():
            if line.startswith("Archive-Asset-Name: "):
                name = line.split(": ", 1)[1]
            elif line.startswith("Archive-Asset-SHA-512-Digest: "):
                digest = line.split(": ", 1)[1]
        if name:
            assets[name] = digest

    # Verify every non-META-INF archive entry has a matching manifest digest.
    checked = 0
    for name in sorted(names):
        if name.endswith("/") or name.startswith("META-INF/"):
            continue
        if name not in assets or not assets[name]:
            sys.stderr.write("FAIL bar-manifest: missing asset digest: %s\n" % name)
            return 1
        data = z.read(name)
        expected_digest = base64.urlsafe_b64encode(
            hashlib.sha512(data).digest()
        ).rstrip(b"=").decode()
        if assets[name] != expected_digest:
            sys.stderr.write("FAIL bar-manifest: digest mismatch: %s\n" % name)
            return 1
        checked += 1

    for spec in args.payload:
        if "=" not in spec:
            sys.stderr.write("FAIL bar-payload: bad --payload %r\n" % spec)
            return 1
        name, local = spec.split("=", 1)
        if name not in names:
            sys.stderr.write("FAIL bar-payload: missing %s in BAR\n" % name)
            return 1
        got = z.read(name)
        try:
            with open(local, "rb") as f:
                want = f.read()
        except OSError as exc:
            sys.stderr.write("FAIL bar-payload: cannot read %s: %s\n" % (local, exc))
            return 1
        if got != want:
            sys.stderr.write(
                "FAIL bar-payload: %s differs (sha256 %s != %s)\n"
                % (name, hashlib.sha256(got).hexdigest(), hashlib.sha256(want).hexdigest())
            )
            return 1

    print("PASS bar-validation: entries=%d assets_verified=%d metadata=PASS payloads=%d"
          % (len(names), checked, len(args.payload)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
