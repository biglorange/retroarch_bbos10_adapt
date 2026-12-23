#!/usr/bin/env python3
"""Add the VMRP core to a RetroArch BB10 BAR.

The original BAR is signed.  Modifying it invalidates the signature, so this
script removes the signature files and marks the package as a development-mode
build.  Such a BAR can be sideloaded on a device with development mode enabled;
otherwise re-sign it with your own BlackBerry signing keys.
"""

import argparse
import base64
import hashlib
import os
import re
import shutil
import sys
import tempfile
import zipfile


def sha512_urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha512(data).digest()).rstrip(b"=").decode("ascii")


BAR_SEGMENT_RE = r"(0|[1-9][0-9]{0,2})"
BAR_BUILD_RE = r"(0|[1-9][0-9]{0,4})"
BAR_VERSION_RE = re.compile(
    BAR_SEGMENT_RE + r"\." + BAR_SEGMENT_RE + r"\." + BAR_SEGMENT_RE + r"\." + BAR_BUILD_RE
)


def validate_bar_version(version: str) -> str:
    m = BAR_VERSION_RE.fullmatch(version) if isinstance(version, str) else None
    if not m or int(m.group(4)) > 65535:
        raise ValueError(
            "invalid BAR application version %r "
            "(expected X.Y.Z.W with X/Y/Z in 0..999, W in 0..65535, no leading zeros)"
            % (version,)
        )
    return version


def update_descriptor_version(root: str, version: str) -> None:
    validate_bar_version(version)
    desc_path = os.path.join(root, "native", "bar-descriptor.xml")
    if os.path.exists(desc_path):
        with open(desc_path, "r", encoding="utf-8", errors="replace") as f:
            xml = f.read()
        parts = version.split(".")
        xml = re.sub(r"<versionNumber>[^<]*</versionNumber>",
                     "<versionNumber>%s</versionNumber>" % ".".join(parts[:3]), xml)
        xml = re.sub(r"<buildId>[^<]*</buildId>",
                     "<buildId>%s</buildId>" % parts[3], xml)
        with open(desc_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(xml)


def apply_application_version(root: str, version: str) -> None:
    """Set BAR manifest/descriptor numeric version without touching the Package-Id."""
    validate_bar_version(version)
    manifest_path = os.path.join(root, "META-INF", "MANIFEST.MF")
    with open(manifest_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    out = []
    for line in lines:
        if line.startswith("Package-Version:"):
            line = "Package-Version: " + version
        elif line.startswith("Application-Version:"):
            line = "Application-Version: " + version
        out.append(line)
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    update_descriptor_version(root, version)


def rebuild_manifest(root: str, application_version: str = None) -> None:
    manifest_path = os.path.join(root, "META-INF", "MANIFEST.MF")
    if application_version:
        validate_bar_version(application_version)
    with open(manifest_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()

    # Everything before the first asset block is package/application metadata.
    # Keep all sections; only the asset digests are regenerated.
    asset_start = len(lines)
    for i, line in enumerate(lines):
        if line.startswith("Archive-Asset-Name:"):
            asset_start = i
            break

    header = []
    for line in lines[:asset_start]:
        if line.startswith("Application-Development-Mode:"):
            line = "Application-Development-Mode: true"
        if application_version:
            if line.startswith("Package-Version:"):
                line = "Package-Version: " + application_version
            elif line.startswith("Application-Version:"):
                line = "Application-Version: " + application_version
        header.append(line)
    while header and not header[-1].strip():
        header.pop()

    # Descriptor version must be updated BEFORE hashing BAR assets, otherwise
    # the descriptor digest recorded in MANIFEST.MF is stale.
    if application_version:
        update_descriptor_version(root, application_version)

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


def patch_retroarch_cfg(root: str) -> None:
    """Make BB10 scaling sharp and aspect-correct.

    The stock config leaves video_smooth at its default (bilinear), which
    stretches a 240x320 J2ME canvas to the Q10 panel and looks soft.  Later
    keys win in RetroArch's config parser, so append the overrides.
    """
    path = os.path.join(root, "native", "retroarch.cfg")
    if not os.path.exists(path):
        return
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write("\n# BB10 Q10: keep J2ME pixels sharp and 3:4 aspect-correct.\n")
        f.write("video_smooth = false\n")
        f.write("video_aspect_ratio = 1.0\n")
        f.write("video_aspect_ratio_auto = false\n")
        f.write("video_force_aspect = true\n")
        f.write("video_scale_integer = false\n")
        f.write("video_crop_overscan = false\n")
        f.write("video_shader_enable = false\n")
        f.write("video_filter =\n")
        f.write("# Q10 physical keyboard: open RetroArch RGUI/Quick Menu with M.\n")
        f.write("input_menu_toggle = m\n")


def add_tree(src: str, dst: str) -> None:
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("bar", help="original RetroArch .bar")
    parser.add_argument("dist", help="directory containing vmrp_qnx/ and runtime/")
    parser.add_argument("output", help="output .bar")
    args = parser.parse_args()

    dist = os.path.abspath(args.dist)
    core = os.path.join(dist, "vmrp_qnx")
    runtime = os.path.join(dist, "vmrp_qnx", "runtime")
    required = [
        os.path.join(core, "vmrp_libretro_qnx.so"),
        os.path.join(core, "vmrp_libretro.info"),
        os.path.join(runtime, "cfunction.ext"),
    ]
    for path in required:
        if not os.path.exists(path):
            print("missing: " + path, file=sys.stderr)
            return 1

    with tempfile.TemporaryDirectory(prefix="ra-bar-") as tmp:
        with zipfile.ZipFile(args.bar) as z:
            z.extractall(tmp)

        add_tree(os.path.join(core, "vmrp_libretro_qnx.so"),
                 os.path.join(tmp, "native", "lib", "vmrp_libretro_qnx.so"))
        add_tree(os.path.join(core, "vmrp_libretro.info"),
                 os.path.join(tmp, "native", "info", "vmrp_libretro.info"))

        # Preferred Java core: nano_j2me.  It embeds the J2ME runtime, so no
        # external JVM or class library is needed.
        nano_core = os.path.join(dist, "nano-j2me", "nano_j2me_libretro_qnx.so")
        nano_info = os.path.join(dist, "nano-j2me", "nano_j2me_libretro.info")
        if os.path.exists(nano_core) and os.path.exists(nano_info):
            add_tree(nano_core,
                     os.path.join(tmp, "native", "lib", "nano_j2me_libretro_qnx.so"))
            add_tree(nano_info,
                     os.path.join(tmp, "native", "info", "nano_j2me_libretro.info"))

        # Optional SquirrelJME NanoCoat Java core.  RetroArch's BB10 core
        # scanner maps *_qnx.so to the same base name with .info.
        java_core = os.path.join(dist, "java", "squirreljme_libretro_qnx.so")
        java_info = os.path.join(dist, "java", "squirreljme_libretro.info")
        if os.path.exists(java_core) and os.path.exists(java_info):
            add_tree(java_core,
                     os.path.join(tmp, "native", "lib", "squirreljme_libretro_qnx.so"))
            add_tree(java_info,
                     os.path.join(tmp, "native", "info", "squirreljme_libretro.info"))

        # The runtime files are read from the BB10 system directory, not from
        # the BAR.  They are placed next to the BAR for a manual SD-card copy.
        # Do not embed them in native/lib: RetroArch would try to load them.
        patch_retroarch_cfg(tmp)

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
    print("runtime files are in " + runtime)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
