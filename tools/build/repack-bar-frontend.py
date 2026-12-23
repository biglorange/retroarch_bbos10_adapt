#!/usr/bin/env python3
"""Build a verification BAR whose native/RetroArch is the rebuilt frontend.

Takes an existing RA 1.3.6.3-ES2 BAR (signed or already repacked), swaps in a
new frontend binary, strips the signature files, rebuilds the asset digests
and keeps `Application-Development-Mode: false` (a development-mode package is
refused with 550 ApplicationModeMismatchError on this device).

The manifest logic is imported from bb10-mrp/tools/repack_bar.py so there is
one implementation; that file is only read, never modified.

Usage:
  repack-bar-frontend.py --base dist/....bar --frontend work/build/.../RetroArch \
      --output /tmp/opencode/ra-verify/RetroArch-...-frontend64.bar
"""
import argparse
import importlib.util
import os
import shutil
import sys
import tempfile
import zipfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REPACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "repack_bar.py")

SIG_FILES = ("AUTHOR.EC", "AUTHOR.SF", "RDK.EC", "RDK.SF")
KEEP_DEV_MODE_FALSE = ("Application-Development-Mode: true",
                       "Application-Development-Mode: false")


def load_repack():
    spec = importlib.util.spec_from_file_location("repack_bar", REPACK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def force_release_mode(root):
    """Keep dev-mode false: repack_bar sets it true, which the device rejects."""
    path = os.path.join(root, "META-INF", "MANIFEST.MF")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    for old in KEEP_DEV_MODE_FALSE:
        text = text.replace(old, "Application-Development-Mode: false")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="existing RA bar to start from")
    ap.add_argument("--frontend", required=True, help="new native/RetroArch")
    ap.add_argument("--output", required=True, help="output .bar")
    ap.add_argument("--keep-sig", action="store_true",
                    help="do not strip signature files (only for re-signing)")
    ap.add_argument("--application-version", default=None,
                    help="numeric BAR Application-Version (X.Y.Z.W)")
    args = ap.parse_args()

    repack = load_repack()

    if not os.path.isfile(args.frontend):
        sys.exit("missing frontend: " + args.frontend)
    if os.path.getsize(args.frontend) < 500000:
        sys.exit("frontend looks too small: " + args.frontend)

    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ra-fe-bar-") as tmp:
        with zipfile.ZipFile(args.base) as z:
            z.extractall(tmp)

        dst = os.path.join(tmp, "native", "RetroArch")
        if not os.path.exists(dst):
            sys.exit("base bar has no native/RetroArch")
        old_size = os.path.getsize(dst)
        shutil.copy2(args.frontend, dst)
        os.chmod(dst, 0o555)

        if not args.keep_sig:
            for name in SIG_FILES:
                p = os.path.join(tmp, "META-INF", name)
                if os.path.exists(p):
                    os.remove(p)

        repack.rebuild_manifest(tmp, application_version=args.application_version)
        force_release_mode(tmp)
        # rebuild_manifest already ran once; the mode edit only touches a
        # header line, so the asset digests stay valid.

        tmp_out = args.output + ".tmp"
        with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as z:
            for dirpath, dirnames, filenames in os.walk(tmp):
                dirnames.sort()
                for name in sorted(filenames):
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, tmp)
                    z.write(full, rel)
        os.replace(tmp_out, args.output)

    print("base bar     : %s" % args.base)
    print("frontend     : %s (%d bytes)" % (args.frontend,
                                            os.path.getsize(args.frontend)))
    print("old frontend : %d bytes" % old_size)
    print("output       : %s (%d bytes)" % (args.output,
                                            os.path.getsize(args.output)))


if __name__ == "__main__":
    main()
