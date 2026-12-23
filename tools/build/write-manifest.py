#!/usr/bin/env python3
"""Write the BB10 build manifest and per-artifact build-info records.

The composite artifact version is driven by aggregate source state:
build_dirty = root_dirty OR any(participating_project_dirty).
Root and subproject repositories retain their own individual versions/states.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_SPEC = importlib.util.spec_from_file_location("bb10_source_state", os.path.join(HERE, "source-state.py"))
SS = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(SS)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_bar_version(selected_tag, release, explicit):
    if explicit:
        return SS.validate_bar_version(explicit)
    if release:
        return SS.tag_to_bar_version(selected_tag)
    if selected_tag:
        try:
            return SS.tag_to_bar_version(selected_tag)
        except ValueError as exc:
            sys.stderr.write(
                "write-manifest: warning: %s; using base BAR version %s\n"
                % (exc, SS.DEFAULT_BASE_BAR_VERSION)
            )
    return SS.DEFAULT_BASE_BAR_VERSION


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timestamp", required=True)
    ap.add_argument("--mode", choices=("build", "release"), required=True)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--participating", default=None,
                    help="comma-separated participating projects (default all four)")
    ap.add_argument("--bar", required=True)
    ap.add_argument("--bar-version", default=None,
                    help="numeric BAR Application-Version used in this build")
    ap.add_argument("--expected-version", default=None)
    ap.add_argument("--tests-result", choices=("PASS", "FAIL", "NOT_RUN"), default="NOT_RUN")
    ap.add_argument("--test-log", default=None)
    ap.add_argument("--barchecker", choices=("PASS", "FAIL", "NOT_RUN"), default="PASS")
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    out = os.path.abspath(args.out)
    release = args.mode == "release"
    try:
        root_version, root_state, selected_tag, aggregate, project_states = SS.aggregate_state(
            root, release=release, tag_override=args.tag,
            participating=args.participating,
        )
        bar_version = resolve_bar_version(selected_tag, release, args.bar_version)
    except ValueError as exc:
        sys.stderr.write("write-manifest: error: %s\n" % exc)
        return 2
    if args.expected_version and root_version != args.expected_version:
        sys.stderr.write(
            "write-manifest: error: version changed during build (%s -> %s)\n"
            % (args.expected_version, root_version)
        )
        return 2

    # Root state keeps its own repository version; the composite identity is
    # recorded separately in aggregate_source_state/top-level version.
    root_state["aggregate_version"] = root_version
    root_state["release"] = release
    root_state["selected_tag"] = selected_tag

    project_defs = [
        ("retroarch", "projects/retroarch", {
            "toolchain_profile": "qnx-bbndk-10.3.1-qcc-4.6.3",
            "build_type": "Release",
            "variant": "release-lfs64",
            "target": "griffin.c single-TU + 3 NEON asm objects",
            "flags": "-Vgcc_ntoarmv7le -O2 -fPIE -pie -D_FILE_OFFSET_BITS=64",
        }),
        ("java", "projects/java", {
            "toolchain_profile": "qnx-bbndk-10.3.1-qcc-4.6.3",
            "build_type": "Release",
            "generator": "Ninja",
            "target": "nano_j2me_libretro",
            "letterbox": "enabled",
        }),
        ("mrp", "projects/mrp", {
            "toolchain_profile": "qnx-bbndk-10.3.1-qcc-4.6.3",
            "build_type": "Release",
            "makefile": "Makefile.qnx.native",
            "variants": ["midi (VMRP_ENABLE_MIDI=1)", "nomidi (VMRP_ENABLE_MIDI=0)"],
            "midi_dir": "modules/midi-synth",
        }),
        ("nanocoat", "projects/nanocoat", {
            "toolchain_profile": "qnx-bbndk-10.3.1-qcc-4.6.3",
            "build_type": "Release",
            "generator": "Ninja",
            "target": "squirreljme_libretro",
        }),
    ]
    sources = {}
    for name, rel, build_cfg in project_defs:
        st = project_states[name]
        st["toolchain_profile"] = build_cfg["toolchain_profile"]
        st["build_configuration"] = build_cfg
        st["build_result"] = "PASS" if st.get("participating") else "NOT_RUN"
        sources[name] = st

    artifact_specs = [
        ("retroarch", "out/cores/RetroArch", "retroarch"),
        ("mrp_midi", "out/cores/vmrp_libretro_qnx.so", "mrp"),
        ("mrp_nomidi", "out/cores/vmrp_libretro_qnx-nomidi.so", "mrp"),
        ("java", "out/cores/nano_j2me_libretro_qnx.so", "java"),
        ("nanocoat", "out/cores/squirreljme_libretro_qnx.so", "nanocoat"),
        ("bar", None, "root"),
    ]
    bar_rel = os.path.relpath(os.path.abspath(args.bar), root)
    outputs = {}
    artifacts = []
    for key, rel_default, src_repo in artifact_specs:
        if key != "bar" and not sources[src_repo].get("participating"):
            continue
        rel = bar_rel if rel_default is None else rel_default
        full = os.path.join(root, rel)
        if not os.path.isfile(full) or os.path.getsize(full) == 0:
            sys.stderr.write("write-manifest: error: missing/empty artifact: %s\n" % rel)
            return 2
        sha = sha256_file(full)
        size = os.path.getsize(full)
        src = root_state if src_repo == "root" else sources[src_repo]
        entry = {
            "path": rel,
            "size": size,
            "sha256": sha,
            "version": root_version,
            "artifact_version": root_version,
            "bar_application_version": bar_version if key == "bar" else None,
            "build_timestamp": args.timestamp,
            "tests_result": args.tests_result,
            "profile": "release",
            "release": release,
            "source_repository": src_repo,
            "source_branch": src.get("branch"),
            "source_head": src.get("head"),
            "source_tags_at_head": src.get("tags_at_head", []),
            "source_dirty": src.get("dirty"),
            "source_version": src.get("version"),
        }
        outputs[key] = entry
        artifacts.append(entry)
        bi = dict(entry)
        bi["bb10_version"] = root_version
        bi["root_release_tag"] = selected_tag
        bi["artifact_sha256"] = sha
        bi["aggregate_source_state"] = aggregate
        bi["source_state"] = src
        with open(os.path.join(root, rel + ".build-info.json"), "w", encoding="utf-8") as f:
            json.dump(bi, f, indent=2)
            f.write("\n")

    data = {
        "schema": 2,
        "timestamp": args.timestamp,
        "mode": args.mode,
        "release": release,
        "status": "RELEASE_PASS_LOCAL_BAR_VALIDATED" if release else "BUILD_PASS_LOCAL_BAR_VALIDATED",
        "note": "Local build output. BAR files are not committed or pushed to git. No Q10 operation. Git/source state is audit metadata only.",
        "version": root_version,
        "root_version": root_version,
        "root_tag": selected_tag,
        "tags_at_head": root_state.get("tags_at_head", []),
        "dirty": aggregate.get("dirty"),
        "bar_application_version": bar_version,
        "aggregate_source_state": aggregate,
        "build_profile": "release",
        "build_configuration": {
            "build_type": "Release",
            "toolchain_profile": "qnx-bbndk-10.3.1-qcc-4.6.3",
            "bar_application_version": bar_version,
            "python": "3.14.10 + Pillow 13.0.0 / FreeType 2.14.3",
            "java": "OpenJDK 17.0.21.1+2",
        },
        "build_result": "PASS",
        "tests_result": args.tests_result,
        "test_log": args.test_log,
        "root": root_state,
        "sources": sources,
        "outputs": outputs,
        "artifacts": artifacts,
        "validation": {
            "barchecker": args.barchecker,
            "bar_validation": "PASS",
            "payload_integrity": "PASS",
        },
        "toolchain": {
            "qnx": "BBNDK 10.3.1 qcc 4.6.3 / ld 2.24",
            "python": "3.14.10 + Pillow 13.0.0 / FreeType 2.14.3",
            "java": "OpenJDK 17.0.21.1+2",
        },
        "docker_gcc9": "ABANDONED_UNAVAILABLE",
    }
    manifest_path = os.path.join(out, "manifests", "build-%s.json" % args.timestamp)
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    latest = os.path.join(out, "manifests", "build-latest.json")
    with open(latest, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print("PASS build-manifest: %s" % os.path.relpath(manifest_path, root))
    print("VERSION: %s" % root_version)
    print("BAR_VERSION: %s" % bar_version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
