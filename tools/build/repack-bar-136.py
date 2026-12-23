#!/usr/bin/env python3
"""Repack a RetroArch 1.3.6.3-ES2 BB10 BAR with the migrated cores.

The installed 1.3.6 app uses this BAR asset layout (verified on a Q10):

    native/RetroArch
    native/bar-descriptor.xml
    native/assets/cores/*.so          -> extracted to data/cores
    native/assets/info/*.info         -> extracted to data/info
    native/assets/assets/...          -> extracted to data/assets
    native/assets/overlays/...

So adding cores does NOT need a bar-descriptor.xml change: the existing
"cores" and "info" asset entries already map to those paths.

The original BAR is signed.  Modifying it invalidates the signature; this
script removes the signature files.  It keeps the release-mode flag so the
package can overwrite the installed release app (a development-mode package
causes 550 ApplicationModeMismatchError).  The result is unsigned; sideload it
with development mode enabled, or re-sign it with your own BlackBerry signing
keys.

Usage:
    ./repack-bar-136.py RetroArch-1_3_6_3-ES2.bar out.bar
    ./repack-bar-136.py --cores ../cores --info ../cores in.bar out.bar
"""

import argparse
import base64
import hashlib
import os
import shutil
import sys
import tempfile
import zipfile

CORES = (
    "vmrp_libretro_qnx.so",
    "nano_j2me_libretro_qnx.so",
)
INFOS = (
    "vmrp_libretro.info",
    "nano_j2me_libretro.info",
)
# Stock 1.3.6 BAR ships fceu_next/snes9x_next cores but no matching .info.
EXTRA_INFOS = (
    "fceu_next_libretro.info",
    "snes9x_next_libretro.info",
)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_FONT = os.path.join(ROOT, "artifacts", "baselines", "baseline-20261207", "MHeiM.ttf")
FONT_DESTS = (
    "native/assets/assets/glui/font.ttf",
    "native/assets/assets/fonts/MHeiM.ttf",
)


def sha512_urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha512(data).digest()).rstrip(b"=").decode("ascii")


def rebuild_manifest(root: str) -> None:
    manifest_path = os.path.join(root, "META-INF", "MANIFEST.MF")
    with open(manifest_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    asset_start = len(lines)
    for i, line in enumerate(lines):
        if line.startswith("Archive-Asset-Name:"):
            asset_start = i
            break

    header = []
    for line in lines[:asset_start]:
        # The installed 1.3.6 app is a release-mode package.  A development-mode
        # repack is rejected with 550 ApplicationModeMismatchError when used to
        # overwrite it, even with development mode enabled on the device.
        if line.startswith("Application-Development-Mode:"):
            line = "Application-Development-Mode: false"
        header.append(line)
    while header and not header[-1].strip():
        header.pop()

    assets = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if rel.startswith("META-INF/"):
                continue
            with open(full, "rb") as f:
                data = f.read()
            block = [
                "Archive-Asset-Name: " + rel,
                "Archive-Asset-SHA-512-Digest: " + sha512_urlsafe(data),
            ]
            if data.startswith(b"\x7fELF"):
                block.append("Archive-Asset-Type: Qnx/Elf")
            assets.append("\n".join(block))

    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(header) + "\n\n")
        f.write("\n\n".join(assets) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cores", default=os.path.join(ROOT, "artifacts", "cores"))
    parser.add_argument("--info", default=None, help="defaults to --cores")
    parser.add_argument("--extra-info", default=os.path.join(ROOT, "config", "info"))
    parser.add_argument("--font", default=DEFAULT_FONT)
    parser.add_argument("bar")
    parser.add_argument("output")
    args = parser.parse_args()

    cores_dir = os.path.abspath(args.cores)
    info_dir = os.path.abspath(args.info or args.cores)
    extra_info_dir = os.path.abspath(args.extra_info)
    font_path = os.path.abspath(args.font)
    for name in CORES:
        if not os.path.isfile(os.path.join(cores_dir, name)):
            print("missing core: " + os.path.join(cores_dir, name), file=sys.stderr)
            return 1
    for name in INFOS:
        if not os.path.isfile(os.path.join(info_dir, name)):
            print("missing info: " + os.path.join(info_dir, name), file=sys.stderr)
            return 1
    for name in EXTRA_INFOS:
        if not os.path.isfile(os.path.join(extra_info_dir, name)):
            print("missing extra info: " + os.path.join(extra_info_dir, name), file=sys.stderr)
            return 1
    if not os.path.isfile(font_path):
        print("missing font: " + font_path, file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory(prefix="ra136-bar-") as tmp:
        with zipfile.ZipFile(args.bar) as z:
            z.extractall(tmp)

        dst_cores = os.path.join(tmp, "native", "assets", "cores")
        dst_info = os.path.join(tmp, "native", "assets", "info")
        os.makedirs(dst_cores, exist_ok=True)
        os.makedirs(dst_info, exist_ok=True)

        for name in CORES:
            shutil.copy2(os.path.join(cores_dir, name), os.path.join(dst_cores, name))
        for name in INFOS:
            shutil.copy2(os.path.join(info_dir, name), os.path.join(dst_info, name))
        for name in EXTRA_INFOS:
            shutil.copy2(os.path.join(extra_info_dir, name), os.path.join(dst_info, name))
        for rel in FONT_DESTS:
            dst = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(font_path, dst)

        for sig in ("AUTHOR.EC", "AUTHOR.SF", "RDK.EC", "RDK.SF"):
            path = os.path.join(tmp, "META-INF", sig)
            if os.path.exists(path):
                os.remove(path)

        rebuild_manifest(tmp)

        with zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED) as z:
            for dirpath, dirnames, filenames in os.walk(tmp):
                dirnames.sort()
                for name in sorted(filenames):
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, tmp).replace(os.sep, "/")
                    z.write(full, rel)

    print("wrote " + args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
