#!/usr/bin/env python3
"""Resolve and validate explicit build source paths for BB10 builds.

Default source paths are the formal checkouts under `projects/`. Explicit
paths are allowed (for example test worktrees) but must exist, be the top
level of a Git worktree belonging to the expected project repository, and
contain the expected project marker files.  This records real source identity
for the build manifest/report; it never modifies any source tree.
"""
import argparse
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_SPEC = importlib.util.spec_from_file_location("bb10_build_config", os.path.join(HERE, "build-config.py"))
BC = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(BC)

PROJECTS = {
    "retroarch": {
        "default_rel": "projects/retroarch",
        "origin_hint": "retroarch",
        "markers": [
            "griffin/griffin.c",
            "libretro-common/include",
            "bb10-adapt/scripts/build-retroarch-136.sh",
        ],
    },
    "java": {
        "default_rel": "projects/java",
        "origin_hint": "nano-j2me",
        "markers": [
            "CMakeLists.txt",
            "src/port/libretro",
            "bb10-adapt/scripts/build-nano-136.sh",
        ],
    },
    "mrp": {
        "default_rel": "projects/mrp",
        "origin_hint": "vmrp",
        "markers": [
            "Makefile.qnx.native",
            "bridge.c",
            "frontends/libretro/libretro.c",
        ],
    },
}

VARIANTS = BC.VARIANTS


def git_text(repo, args):
    if shutil.which("git") is None:
        return None
    p = subprocess.run(["git", "-C", repo] + args, capture_output=True, text=True)
    if p.returncode != 0:
        return None
    return p.stdout.strip()


def resolve_project(root, name, raw_path):
    spec = PROJECTS[name]
    default_path = os.path.join(root, spec["default_rel"])
    candidate = raw_path if raw_path else default_path
    path = os.path.realpath(candidate)
    result = {
        "name": name,
        "configured_path": candidate,
        "source_path": path,
        "is_default": path == os.path.realpath(default_path),
        "validation": "FAIL",
        "errors": [],
        "markers": {},
        "is_git_repo": False,
        "top_level": None,
        "branch": None,
        "head": None,
        "dirty": None,
        "origin_url": None,
    }
    if not os.path.isdir(path):
        result["errors"].append("source directory does not exist: %s" % candidate)
        return result
    for marker in spec["markers"]:
        ok = os.path.exists(os.path.join(path, marker))
        result["markers"][marker] = ok
        if not ok:
            result["errors"].append("missing required source marker: %s" % marker)

    top = git_text(path, ["rev-parse", "--show-toplevel"])
    if not top:
        result["errors"].append("not inside a Git worktree: %s" % path)
    else:
        result["is_git_repo"] = True
        top = os.path.realpath(top)
        result["top_level"] = top
        if top != path:
            result["errors"].append(
                "source path is not the Git worktree top level (top=%s)" % top
            )
    if result["is_git_repo"]:
        result["branch"] = git_text(path, ["rev-parse", "--abbrev-ref", "HEAD"])
        result["head"] = git_text(path, ["rev-parse", "HEAD"])
        status = git_text(path, ["status", "--porcelain"])
        result["dirty"] = bool(status)
        result["origin_url"] = git_text(path, ["remote", "get-url", "origin"])
        origin = (result["origin_url"] or "").lower()
        if spec["origin_hint"] not in origin:
            result["errors"].append(
                "Git origin does not look like the expected %s repository: %s"
                % (name, result["origin_url"] or "<missing>")
            )
    if not result["errors"]:
        result["validation"] = "PASS"
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--java-source", default="")
    ap.add_argument("--mrp-source", default="")
    ap.add_argument("--retroarch-source", default="")
    ap.add_argument("--output-dir", default="")
    ap.add_argument("--retroarch-variant", default="release",
                    choices=sorted(VARIANTS))
    ap.add_argument("--platform", default=BC.BB10_QNX_PLATFORM)
    ap.add_argument("--build-type", default="release",
                    choices=sorted(BC.BB10_QNX_BUILD_TYPES))
    ap.add_argument("--format", choices=("json", "sh"), default="json")
    ap.add_argument("--output", default="", help="also write JSON evidence here")
    args = ap.parse_args(argv)

    root = os.path.realpath(args.root)
    raws = {
        "retroarch": args.retroarch_source,
        "java": args.java_source,
        "mrp": args.mrp_source,
    }
    try:
        lfs64 = BC.resolve_lfs64(args.platform, args.build_type,
                                 args.retroarch_variant)
    except ValueError as exc:
        print("select-sources: error: %s" % exc, file=sys.stderr)
        return 2
    data = {
        "schema": 1,
        "root": root,
        "platform": args.platform,
        "build_type": args.build_type,
        "output_dir": os.path.realpath(args.output_dir) if args.output_dir
        else os.path.join(root, "out"),
        "retroarch_variant": args.retroarch_variant,
        "retroarch_lfs64": lfs64,
        "projects": {},
        "validation": "PASS",
    }
    for name in ("retroarch", "java", "mrp"):
        item = resolve_project(root, name, raws[name])
        data["projects"][name] = item
        if item["validation"] != "PASS":
            data["validation"] = "FAIL"

    if args.output:
        out_dir = os.path.dirname(os.path.abspath(args.output))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")

    if args.format == "sh":
        if data["validation"] != "PASS":
            for item in data["projects"].values():
                for err in item["errors"]:
                    print("select-sources: %s: %s" % (item["name"], err), file=sys.stderr)
            return 1
        lfs = data["retroarch_lfs64"]
        vals = {
            "BB10_SELECTED_RETROARCH_SOURCE": data["projects"]["retroarch"]["source_path"],
            "BB10_SELECTED_JAVA_SOURCE": data["projects"]["java"]["source_path"],
            "BB10_SELECTED_MRP_SOURCE": data["projects"]["mrp"]["source_path"],
            "BB10_SELECTED_RETROARCH_VARIANT": data["retroarch_variant"],
            "BB10_SELECTED_LFS64_ENABLED": "1" if lfs["lfs64_enabled"] else "0",
            "BB10_SELECTED_EXTRA_CFLAGS": lfs["extra_cflags"],
            "BB10_SELECTED_RELEASE_ELIGIBLE": "1" if lfs["release_eligible"] else "0",
            "BB10_SELECTED_CANONICAL_VARIANT": lfs["canonical_variant"] or "",
            "BB10_SELECTED_OUTPUT_DIR": data["output_dir"],
        }
        for k, v in vals.items():
            print("%s=%s" % (k, shlex.quote(v)))
        return 0

    print(json.dumps(data, ensure_ascii=False, indent=2))
    if data["validation"] != "PASS":
        for item in data["projects"].values():
            for err in item["errors"]:
                print("select-sources: %s: %s" % (item["name"], err), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
