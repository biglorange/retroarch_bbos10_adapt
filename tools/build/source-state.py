#!/usr/bin/env python3
"""Source-state, aggregate-dirty and tag-based version helper for BB10 builds.

Git information is recorded for identification and audit only. It is never
used as a build or release gate. Only release tag selection requires a single
tag that resolves to the current root HEAD (or an explicit --tag pointing
there); multiple tags require an explicit --tag for release.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

MAX_LIST = 50
DEFAULT_BASE_BAR_VERSION = "1.3.6.3"
DEFAULT_PROJECTS = (
    ("retroarch", "projects/retroarch"),
    ("java", "projects/java"),
    ("mrp", "projects/mrp"),
    ("nanocoat", "projects/nanocoat"),
)
PROJECT_PATHS = {name: rel for name, rel in DEFAULT_PROJECTS}
PROJECT_NAMES_BY_PATH = {rel: name for name, rel in DEFAULT_PROJECTS}
BAR_VERSION_RE = None


def _git_bytes(repo, args):
    if shutil.which("git") is None:
        return None
    try:
        p = subprocess.run(["git", "-C", repo] + args, capture_output=True)
    except Exception:
        return None
    if p.returncode != 0:
        return None
    return p.stdout


def _git_text(repo, args):
    out = _git_bytes(repo, args)
    if out is None:
        return None
    return out.decode("utf-8", "replace").strip()


def _git_raw_text(repo, args):
    out = _git_bytes(repo, args)
    if out is None:
        return None
    return out.decode("utf-8", "replace")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _untracked_info(repo):
    raw = _git_bytes(repo, ["ls-files", "--others", "--exclude-standard", "-z"])
    if raw is None:
        return [], None
    items = [x.decode("utf-8", "surrogateescape") for x in raw.split(b"\0") if x]
    if not items:
        return [], None
    h = hashlib.sha256()
    for rel in sorted(items):
        p = os.path.join(repo, rel)
        h.update(rel.encode("utf-8", "surrogateescape"))
        h.update(b"\0")
        try:
            if os.path.isfile(p) and not os.path.islink(p):
                with open(p, "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
            elif os.path.islink(p):
                h.update(os.readlink(p).encode("utf-8", "surrogateescape"))
            else:
                h.update(b"<non-regular>")
        except OSError:
            h.update(b"<unreadable>")
        h.update(b"\0")
    return items, h.hexdigest()


def _tracked_diff_digest(repo):
    d1 = _git_bytes(repo, ["diff", "--binary"])
    d2 = _git_bytes(repo, ["diff", "--cached", "--binary"])
    if not d1 and not d2:
        return None
    h = hashlib.sha256()
    h.update(b"unstaged\0")
    h.update(d1 or b"")
    h.update(b"\0staged\0")
    h.update(d2 or b"")
    return h.hexdigest()


def _split_status(status_text):
    staged = []
    modified = []
    untracked = []
    for line in status_text.splitlines():
        if len(line) < 3:
            continue
        x, y = line[0], line[1]
        path = line[3:]
        if x == "?" and y == "?":
            untracked.append(path)
            continue
        if x not in (" ", "?"):
            staged.append(path)
        if y != " ":
            modified.append(path)
    return staged, modified, untracked


def _select_version(tags_at_head, head, dirty):
    tags = sorted(tags_at_head)
    if len(tags) == 1:
        base = tags[0]
        kind = "tag"
        selected = base
    elif len(tags) > 1:
        # Ambiguous HEAD tags are never resolved by lexical sorting: use the
        # dev identity for ordinary builds and record all tags in state.
        if head and head != "unknown":
            base = "dev-g" + head[:7]
            kind = "dev-multiple-tags"
        else:
            base = "dev-unknown"
            kind = "unknown"
        selected = None
    elif head and head != "unknown":
        base = "dev-g" + head[:7]
        kind = "dev"
        selected = None
    else:
        base = "dev-unknown"
        kind = "unknown"
        selected = None
    version = base + ("-dirty" if dirty is True else "")
    return version, base, kind, selected


def repo_state(repo, name, rel_path):
    git_available = shutil.which("git") is not None
    inside = _git_text(repo, ["rev-parse", "--is-inside-work-tree"]) if git_available else None
    is_repo = bool(inside == "true")
    state = {
        "repository": name,
        "path": rel_path,
        "source_path": os.path.abspath(repo),
        "git_available": git_available,
        "is_git_repo": is_repo,
        "branch": "unknown",
        "head": "unknown",
        "tags_at_head": [],
        "tags_at_head_count": 0,
        "multiple_tags_at_head": False,
        "selected_tag": None,
        "dirty": None,
        "dirty_status": "unknown",
        "tracked_modified": None,
        "staged_changes": None,
        "untracked_files": None,
        "tracked_modified_count": 0,
        "staged_count": 0,
        "untracked_count": 0,
        "tracked_modified_files": [],
        "staged_files": [],
        "untracked_file_paths": [],
        "tree_hash": "unknown",
        "tracked_diff_digest": None,
        "untracked_digest": None,
        "source_fingerprint": None,
        "source_fingerprint_note": "Audit only; not a build gate. Combines HEAD tree hash, tracked diff digest and untracked-file digest.",
    }
    if is_repo:
        branch = _git_text(repo, ["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown"
        if branch == "HEAD":
            branch = "detached"
        head = _git_text(repo, ["rev-parse", "HEAD"]) or "unknown"
        tags_raw = _git_text(repo, ["tag", "--points-at", "HEAD"]) or ""
        tags = sorted(x for x in tags_raw.splitlines() if x)
        status_text = _git_raw_text(repo, ["status", "--porcelain", "-uall"]) or ""
        staged, modified, untracked_status = _split_status(status_text)
        untracked_ls, untracked_digest = _untracked_info(repo)
        untracked = untracked_ls if untracked_ls else untracked_status
        dirty = bool(staged or modified or untracked)
        tree_hash = _git_text(repo, ["rev-parse", "HEAD^{tree}"]) if head != "unknown" else None
        if not tree_hash:
            tree_hash = "unknown"
        tracked_diff = _tracked_diff_digest(repo)
        fp_parts = [
            "tree=" + tree_hash,
            "tracked_diff=" + (tracked_diff or "none"),
            "untracked=" + (untracked_digest or "none"),
        ]
        state.update(
            branch=branch,
            head=head,
            tags_at_head=tags,
            tags_at_head_count=len(tags),
            multiple_tags_at_head=len(tags) > 1,
            dirty=dirty,
            dirty_status="dirty" if dirty else "clean",
            tracked_modified=bool(modified),
            staged_changes=bool(staged),
            untracked_files=bool(untracked),
            tracked_modified_count=len(modified),
            staged_count=len(staged),
            untracked_count=len(untracked),
            tracked_modified_files=modified[:MAX_LIST],
            staged_files=staged[:MAX_LIST],
            untracked_file_paths=untracked[:MAX_LIST],
            tree_hash=tree_hash,
            tracked_diff_digest=tracked_diff,
            untracked_digest=untracked_digest,
            source_fingerprint=_sha256(("|".join(fp_parts)).encode()),
        )
    version, base, kind, selected = _select_version(
        state["tags_at_head"], state["head"], state["dirty"]
    )
    state["version"] = version
    state["version_base"] = base
    state["version_kind"] = kind
    state["selected_tag"] = selected
    return state


def parse_participating(value):
    if value is None or value == "":
        return [name for name, _rel in DEFAULT_PROJECTS]
    if isinstance(value, (list, tuple)):
        raw = list(value)
    else:
        raw = [x.strip() for x in str(value).split(",") if x.strip()]
    names = []
    for item in raw:
        if item in PROJECT_PATHS:
            name = item
        elif item in PROJECT_NAMES_BY_PATH:
            name = PROJECT_NAMES_BY_PATH[item]
        elif item.startswith("projects/") and os.path.basename(item) in PROJECT_PATHS:
            name = os.path.basename(item)
        else:
            raise ValueError("unknown project in --participating: %s" % item)
        if name not in names:
            names.append(name)
    if not names:
        raise ValueError("--participating selected no projects")
    return names


def parse_source_paths(items):
    result = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError("--source expects NAME=DIR: %s" % item)
        name, path = item.split("=", 1)
        if name not in PROJECT_PATHS:
            raise ValueError("unknown project in --source: %s" % name)
        if not path:
            raise ValueError("empty source path for --source %s" % name)
        result[name] = os.path.abspath(os.path.expanduser(path))
    return result


def aggregate_state(repo, release=False, tag_override=None, participating=None,
                    source_paths=None):
    repo = os.path.abspath(repo)
    participating_names = parse_participating(participating)
    source_paths = source_paths or {}
    root_state = repo_state(repo, "root", ".")
    project_states = {}
    for name, rel in DEFAULT_PROJECTS:
        default_path = os.path.join(repo, rel)
        actual_path = source_paths.get(name, default_path)
        st = repo_state(actual_path, name, rel)
        st["source_path_override"] = (
            os.path.realpath(actual_path) != os.path.realpath(default_path)
        )
        st["participating"] = name in participating_names
        project_states[name] = st

    tags = root_state["tags_at_head"]
    head = root_state["head"]
    if not root_state["is_git_repo"] or head == "unknown":
        if release:
            raise ValueError(
                "release requires Git metadata and a tag at current HEAD; "
                "Git metadata is unavailable or this is not a Git repository"
            )
        base, selected, kind = "dev-unknown", None, "unknown"
    elif release:
        if tag_override:
            commit = _git_text(
                repo, ["rev-parse", "-q", "--verify", "refs/tags/%s^{commit}" % tag_override]
            )
            if not commit:
                raise ValueError("release tag does not exist: %s" % tag_override)
            if commit != head:
                raise ValueError(
                    "release tag %s points to %s, not current HEAD %s"
                    % (tag_override, commit, head)
                )
            base, selected, kind = tag_override, tag_override, "release-tag"
        else:
            if not tags:
                raise ValueError(
                    "release requires a Git tag at current HEAD or --tag <tag>; "
                    "no tags point at HEAD %s" % head
                )
            if len(tags) > 1:
                raise ValueError(
                    "multiple tags at current HEAD %s: %s; release requires explicit --tag <tag>"
                    % (head, ", ".join(sorted(tags)))
                )
            selected = sorted(tags)[0]
            base, kind = selected, "release-tag"
    elif len(tags) == 1:
        selected = tags[0]
        base, kind = selected, "tag"
    elif len(tags) > 1:
        # Ordinary builds must not choose a tag by string sorting when multiple
        # tags point at HEAD; use the dev identity and record all tags.
        sys.stderr.write(
            "source-state: multiple tags at HEAD %s [%s]; ordinary build uses dev identity "
            "dev-g%s (release requires explicit --tag)\n"
            % (head, ", ".join(tags), head[:7])
        )
        base, selected, kind = "dev-g" + head[:7], None, "dev-multiple-tags"
    else:
        base, selected, kind = "dev-g" + head[:7], None, "dev"

    participating_states = [project_states[n] for n in participating_names]
    dirty_values = [root_state["dirty"]] + [st["dirty"] for st in participating_states]
    if any(v is True for v in dirty_values):
        aggregate_dirty = True
    elif all(v is False for v in dirty_values):
        aggregate_dirty = False
    else:
        aggregate_dirty = None
    version = base + ("-dirty" if aggregate_dirty is True else "")

    fp_parts = ["root=" + str(root_state.get("source_fingerprint"))]
    for name in participating_names:
        fp_parts.append("%s=%s" % (name, project_states[name].get("source_fingerprint")))
    aggregate = {
        "version": version,
        "version_base": base,
        "version_kind": kind,
        "selected_tag": selected,
        "tags_at_head": tags,
        "multiple_tags_at_head": len(tags) > 1,
        "dirty": aggregate_dirty,
        "dirty_status": "dirty" if aggregate_dirty is True else (
            "clean" if aggregate_dirty is False else "unknown"
        ),
        "root_dirty": root_state["dirty"],
        "root_version": root_state["version"],
        "participating_projects": participating_names,
        "dirty_by_repository": {
            "root": root_state["dirty"],
            **{name: project_states[name]["dirty"] for name in participating_names},
        },
        "source_fingerprint": _sha256("|".join(fp_parts).encode()),
        "source_fingerprint_note": "Audit only; combines fingerprints of root and participating projects. Not a reproducibility guarantee and never a gate.",
    }
    return version, root_state, selected, aggregate, project_states


def resolve_root_version(repo, release=False, tag_override=None, participating=None):
    version, root_state, selected, aggregate, _projects = aggregate_state(
        repo, release=release, tag_override=tag_override, participating=participating
    )
    return version, root_state, selected, aggregate


# BlackBerry BAR version structure: versionNumber X.Y.Z each 0..999, buildId W 0..65535.
# Leading zeros are rejected to avoid version-identity ambiguity.
BAR_SEGMENT_RE = r"(0|[1-9][0-9]{0,2})"
BAR_BUILD_RE = r"(0|[1-9][0-9]{0,4})"
BAR_VERSION_RE = re.compile(
    BAR_SEGMENT_RE + r"\." + BAR_SEGMENT_RE + r"\." + BAR_SEGMENT_RE + r"\." + BAR_BUILD_RE
)


def validate_bar_version(version):
    if not isinstance(version, str) or not version:
        raise ValueError("BAR numeric version is required")
    m = BAR_VERSION_RE.fullmatch(version)
    if not m or int(m.group(4)) > 65535:
        raise ValueError(
            "unsupported BAR version format: %s "
            "(expected X.Y.Z.W with X/Y/Z in 0..999, W in 0..65535, no leading zeros)"
            % version
        )
    return version


def tag_to_bar_version(tag):
    if tag is None:
        raise ValueError("no tag selected; BAR numeric version requires a release tag")
    if not tag.startswith("v"):
        raise ValueError(
            "unsupported release tag version format: %s "
            "(release tags must use vX.Y.Z.W prefix; X/Y/Z in 0..999, W in 0..65535, no leading zeros)"
            % tag
        )
    try:
        return validate_bar_version(tag[1:])
    except ValueError:
        raise ValueError(
            "unsupported release tag version format: %s "
            "(expected vX.Y.Z.W, X/Y/Z in 0..999, W in 0..65535, no leading zeros)" % tag
        )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_repo = sub.add_parser("repo", help="print JSON source state for one repository")
    p_repo.add_argument("--name", required=True)
    p_repo.add_argument("--path", required=True, help="repository directory on disk")
    p_repo.add_argument("--rel-path", default="")
    p_repo.add_argument("--pretty", action="store_true")

    p_ver = sub.add_parser("version", help="print aggregate version string for root/repo")
    p_ver.add_argument("--repo", required=True)
    p_ver.add_argument("--release", action="store_true")
    p_ver.add_argument("--tag", default=None)
    p_ver.add_argument("--participating", default=None,
                       help="comma-separated participating project names (default all four)")
    p_ver.add_argument("--source", action="append", default=[],
                       metavar="NAME=DIR", help="override project source path (audit/version)")

    p_bar = sub.add_parser("bar-version", help="print BAR numeric Application-Version")
    p_bar.add_argument("--repo", required=True)
    p_bar.add_argument("--release", action="store_true")
    p_bar.add_argument("--tag", default=None)
    p_bar.add_argument("--participating", default=None)
    p_bar.add_argument("--base-version", default=DEFAULT_BASE_BAR_VERSION)
    p_bar.add_argument("--source", action="append", default=[],
                       metavar="NAME=DIR", help="override project source path (audit/version)")

    p_state = sub.add_parser("state", help="print full aggregate state as JSON")
    p_state.add_argument("--repo", required=True)
    p_state.add_argument("--release", action="store_true")
    p_state.add_argument("--tag", default=None)
    p_state.add_argument("--participating", default=None)
    p_state.add_argument("--base-version", default=DEFAULT_BASE_BAR_VERSION)
    p_state.add_argument("--source", action="append", default=[],
                         metavar="NAME=DIR", help="override project source path (audit/version)")
    p_state.add_argument("--pretty", action="store_true")

    p_part = sub.add_parser("normalize-participating",
                            help="validate/normalize comma-separated participating projects")
    p_part.add_argument("--participating", default=None)

    args = ap.parse_args(argv)
    if args.cmd == "normalize-participating":
        try:
            names = parse_participating(args.participating)
        except ValueError as exc:
            sys.stderr.write("source-state: error: %s\n" % exc)
            return 2
        sys.stdout.write(",".join(names) + "\n")
        return 0
    if args.cmd == "repo":
        rel = args.rel_path if args.rel_path else args.name
        st = repo_state(args.path, args.name, rel)
        json.dump(st, sys.stdout, ensure_ascii=False, indent=2 if args.pretty else None)
        if args.pretty:
            sys.stdout.write("\n")
        return 0

    try:
        source_paths = parse_source_paths(getattr(args, "source", []))
        version, root_state, selected, aggregate, projects = aggregate_state(
            args.repo, release=args.release, tag_override=args.tag,
            participating=args.participating, source_paths=source_paths,
        )
        if args.cmd == "version":
            sys.stdout.write(version + "\n")
            return 0
        if args.cmd == "bar-version":
            if args.release:
                numeric = tag_to_bar_version(selected)
                sys.stdout.write(numeric + "\n")
                return 0
            if selected:
                try:
                    numeric = tag_to_bar_version(selected)
                    sys.stdout.write(numeric + "\n")
                    return 0
                except ValueError as exc:
                    sys.stderr.write(
                        "source-state: warning: %s; ordinary build uses base BAR version %s\n"
                        % (exc, args.base_version)
                    )
            sys.stdout.write(args.base_version + "\n")
            return 0
        # state JSON
        if args.release:
            bar_version = tag_to_bar_version(selected)
        elif selected:
            try:
                bar_version = tag_to_bar_version(selected)
            except ValueError as exc:
                sys.stderr.write(
                    "source-state: warning: %s; ordinary build uses base BAR version %s\n"
                    % (exc, args.base_version)
                )
                bar_version = args.base_version
        else:
            bar_version = args.base_version
        doc = {
            "version": version,
            "bar_application_version": bar_version,
            "aggregate_source_state": aggregate,
            "root": root_state,
            "projects": projects,
        }
        json.dump(doc, sys.stdout, ensure_ascii=False, indent=2 if args.pretty else None)
        if args.pretty:
            sys.stdout.write("\n")
        return 0
    except ValueError as exc:
        sys.stderr.write("source-state: error: %s\n" % exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
