#!/usr/bin/env python3
"""Safe repack for unified Q10 candidate. Reads historical base BAR read-only,
writes unique candidate BAR under caller-provided output path. Never touches
historical release directories or formal source."""
import argparse, base64, hashlib, os, shutil, tempfile, zipfile

SIG_FILES = ("AUTHOR.EC", "AUTHOR.SF", "RDK.EC", "RDK.SF")

def sha512_urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(hashlib.sha512(data).digest()).rstrip(b"=").decode("ascii")

def rebuild_manifest(root: str) -> None:
    path = os.path.join(root, "META-INF", "MANIFEST.MF")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    asset_start = len(lines)
    for i, line in enumerate(lines):
        if line.startswith("Archive-Asset-Name:"):
            asset_start = i
            break
    header = []
    for line in lines[:asset_start]:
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
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(header) + "\n\n")
        f.write("\n\n".join(assets) + "\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--frontend", required=True)
    ap.add_argument("--java-core", required=True)
    ap.add_argument("--mrp-core", required=True)
    ap.add_argument("--java-info", required=True)
    ap.add_argument("--mrp-info", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    for p in [args.base, args.frontend, args.java_core, args.mrp_core, args.java_info, args.mrp_info]:
        if not os.path.isfile(p):
            raise SystemExit("missing input: " + p)
    if os.path.abspath(args.output) == os.path.abspath(args.base):
        raise SystemExit("refusing to overwrite base BAR")
    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="unified-q10-bar-", dir=os.path.dirname(os.path.abspath(args.output))) as tmp:
        with zipfile.ZipFile(args.base) as z:
            z.extractall(tmp)
        def replace(src, rel):
            dst = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            os.chmod(dst, 0o555 if rel == "native/RetroArch" else 0o755 if rel.endswith(".so") else 0o644)
        replace(args.frontend, "native/RetroArch")
        replace(args.java_core, "native/assets/cores/nano_j2me_libretro_qnx.so")
        replace(args.mrp_core, "native/assets/cores/vmrp_libretro_qnx.so")
        replace(args.java_info, "native/assets/info/nano_j2me_libretro.info")
        replace(args.mrp_info, "native/assets/info/vmrp_libretro.info")
        for sig in SIG_FILES:
            p = os.path.join(tmp, "META-INF", sig)
            if os.path.exists(p):
                os.remove(p)
        rebuild_manifest(tmp)
        tmp_out = args.output + ".tmp"
        with zipfile.ZipFile(tmp_out, "w", zipfile.ZIP_DEFLATED) as z:
            for dirpath, dirnames, filenames in os.walk(tmp):
                dirnames.sort()
                for name in sorted(filenames):
                    full = os.path.join(dirpath, name)
                    rel = os.path.relpath(full, tmp).replace(os.sep, "/")
                    z.write(full, rel)
        os.replace(tmp_out, args.output)
    print("wrote", args.output, os.path.getsize(args.output))
if __name__ == "__main__":
    main()
