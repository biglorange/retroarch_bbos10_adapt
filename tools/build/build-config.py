#!/usr/bin/env python3
"""BB10/QNX build defaults shared by the root build system.

LFS64 is the default for every BB10/QNX build type.  An explicit
diagnostic-only no-LFS64 variant is still resolvable for audit/tests, but it
is marked as not release-eligible so normal Release/BAR gates can reject it.
Non-BB10 platforms are not overridden here.
"""
import argparse
import json
import sys

LFS64_FLAG = "-D_FILE_OFFSET_BITS=64"
BB10_QNX_PLATFORM = "bb10-qnx"
BB10_QNX_BUILD_TYPES = {
    "release": True,
    "debug": True,
    "test": True,
}

VARIANTS = {
    "release": {
        "canonical_variant": "release",
        "lfs64_enabled": True,
        "lfs64_config": "default-on",
        "extra_cflags": LFS64_FLAG,
        "release_eligible": True,
        "diagnostic_no_lfs64": False,
        "description": "default BB10/QNX Release with LFS64 enabled",
    },
    "release-lfs64": {
        "canonical_variant": "release",
        "lfs64_enabled": True,
        "lfs64_config": "default-on",
        "extra_cflags": LFS64_FLAG,
        "release_eligible": True,
        "diagnostic_no_lfs64": False,
        "description": "compatibility alias for release (identical LFS64 config)",
    },
    "off64": {
        "canonical_variant": "release",
        "lfs64_enabled": True,
        "lfs64_config": "legacy-lfs64-alias",
        "extra_cflags": LFS64_FLAG,
        "release_eligible": True,
        "diagnostic_no_lfs64": False,
        "description": "legacy LFS64-on alias with legacy output path",
    },
    "off32": {
        "canonical_variant": "off32",
        "lfs64_enabled": False,
        "lfs64_config": "diagnostic-off",
        "extra_cflags": "",
        "release_eligible": False,
        "diagnostic_no_lfs64": True,
        "description": "diagnostic-only no-LFS64 variant; not for normal Release/BAR",
    },
}


def normalize_platform(platform):
    value = (platform or "bb10-qnx").strip().lower()
    if value in ("bb10-qnx", "bb10_qnx", "bb10", "qnx"):
        return BB10_QNX_PLATFORM
    return value


def resolve_lfs64(platform=BB10_QNX_PLATFORM, build_type="release", variant=None):
    """Return the effective LFS64 configuration for a platform/build type."""
    plat = normalize_platform(platform)
    bt = (build_type or "release").strip().lower()
    if plat != BB10_QNX_PLATFORM:
        return {
            "platform": plat,
            "build_type": bt,
            "managed": False,
            "lfs64_default": None,
            "lfs64_enabled": None,
            "lfs64_config": "platform-native",
            "extra_cflags": "",
            "release_eligible": None,
            "diagnostic_no_lfs64": False,
            "canonical_variant": None,
            "description": "non-BB10 platform: preserve existing platform configuration",
        }
    if bt not in BB10_QNX_BUILD_TYPES:
        raise ValueError("unsupported BB10/QNX build_type: %s (expected release|debug|test)" % bt)
    default_enabled = BB10_QNX_BUILD_TYPES[bt]
    requested = variant or "release"
    if requested not in VARIANTS:
        raise ValueError("unsupported RetroArch variant: %s (expected %s)" %
                         (requested, "|".join(sorted(VARIANTS))))
    info = dict(VARIANTS[requested])
    # BB10/QNX build types default to ON.  Only the explicit diagnostic
    # variant may turn it off; it is never release-eligible.
    if requested != "off32":
        info["lfs64_enabled"] = bool(default_enabled)
    info.update({
        "platform": plat,
        "build_type": bt,
        "managed": True,
        "lfs64_default": bool(default_enabled),
        "requested_variant": requested,
    })
    return info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--platform", default=BB10_QNX_PLATFORM)
    ap.add_argument("--build-type", default="release")
    ap.add_argument("--variant", default=None)
    args = ap.parse_args(argv)
    try:
        data = resolve_lfs64(args.platform, args.build_type, args.variant)
    except ValueError as exc:
        print("build-config: error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
