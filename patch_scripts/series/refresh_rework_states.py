#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.
"""Replay the pinned Windows patch series and check its SHA-256 manifests."""

import argparse
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import setup
from infra.paths import CHROMIUM_SRC_HELP, default_chromium_src, environment_path
from patch_scripts.series import apply_series, rework
from version import THORIUM_VERSION
from patch_scripts.grd_rebase import resource_validation, sync_grd_strings

DIRECTORY = ROOT / "other/rework-windows"


def git(tree, *args, data=None):
    return subprocess.check_output(["git", "-C", str(tree), *args], input=data)


def sha(path):
    return rework.digest(rework.normalized(rework.file_bytes(path)))


def put(stage, name, data):
    if data is not None:
        target = rework.checked_path(stage, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(rework.normalized(data))


def materialize(tree, stage, names, old_inputs, prefix=""):
    """Read tracked sources from the pinned Git objects, including nested checkouts."""
    names = set(names)
    if git(tree, "ls-tree", "HEAD", "--", ".gitmodules"):
        modules = git(tree, "config", "--blob", "HEAD:.gitmodules", "--get-regexp",
                      r"^submodule\..*\.path$").decode().splitlines()
        for line in modules:
            module = line.split(maxsplit=1)[1]
            start = module + "/"
            nested = {n for n in names if n.startswith(start)}
            if not nested:
                continue
            sub = tree / module
            entry = git(tree, "ls-tree", "HEAD", "--", module).split()
            if (not (sub / ".git").exists() or len(entry) < 3 or entry[0] != b"160000"
                    or git(sub, "rev-parse", "HEAD").strip() != entry[2]):
                raise ValueError(f"sync the pinned dependency {prefix}{module} first")
            materialize(sub, stage, [n[len(start):] for n in nested], old_inputs, prefix + start)
            names -= nested
    if not names:
        return
    ordered = sorted(names)
    requests = "".join(f"HEAD:{name}\n" for name in ordered).encode()
    stream = io.BytesIO(git(tree, "cat-file", "--batch", data=requests))
    for name in ordered:
        path = prefix + name
        header = stream.readline().split()
        if header[-1] == b"missing":
            # The Rust sysroot is distributed as a toolchain package outside Git.
            if path.startswith("third_party/rust-toolchain/"):
                src = tree / name
                if sha(src) != old_inputs.get(path, "-"):
                    raise ValueError(f"{path}: verify the pinned Rust package input before refreshing")
                put(stage, path, rework.file_bytes(src))
            continue
        if header[1] != b"blob":
            raise ValueError(f"{path}: expected a Git blob")
        put(stage, path, stream.read(int(header[2])))
        if stream.read(1) != b"\n":
            raise ValueError(f"{path}: incomplete Git object")


def copy_inputs(tree, stage, names, old_inputs):
    remaining = set(names)
    if not remaining:
        return
    plan = setup.base_copy_plan(ROOT, tree, "default")
    for source, destination in plan.files:
        name = destination.relative_to(tree).as_posix()
        if name in remaining:
            put(stage, name, source.read_bytes())
            remaining.remove(name)
    for source, destination in plan.directories:
        for name in tuple(remaining):
            target = tree / name
            if target.is_relative_to(destination):
                overlay = source / target.relative_to(destination)
                if overlay.is_file():
                    put(stage, name, overlay.read_bytes())
                    remaining.remove(name)
    if remaining:
        materialize(tree, stage, remaining, old_inputs)


def run_translations(tree, stage, paths, old_inputs):
    config = ROOT / "patch_scripts/grd_rebase/config"
    resources = {"BUILD.gn", resource_validation.INSTALLER_EXPORTS, resource_validation.FONT_GRD,
                 *resource_validation.BUNDLE_GRDS.values(), *resource_validation.WINDOWS_MESSAGE_IDS}
    for _, filename in setup.GRD_SYNC_CONFIG_OPTIONS:
        with (config / filename).open(encoding="utf-8", newline="") as f:
            resources.update(row["chromium_path"] for row in csv.DictReader(f))
    parents = {sync_grd_strings.get_translation_grd_path(n) for n in resources
               if n.endswith((".grd", ".grdp"))}
    resources.update(parents)
    for ext in ("*.h", "*.cc"):
        names = git(tree, "ls-files", "-z", "--", f"chrome/installer/{ext}")
        resources.update(n.decode() for n in names.split(b"\0") if n)
    copy_inputs(tree, stage, resources - paths, old_inputs)
    bundles = set()
    pending = set(parents)
    visited = set()
    while pending:
        # Load each level of includes together instead of querying Git once
        # per resource file, including files with no further includes.
        parts = set()
        for name in sorted(pending):
            root = ET.parse(stage / name)
            parts.update(resource_validation.grd_part_paths(name, root.getroot()))
            bundles.update((Path(name).parent / node.attrib["path"]).as_posix()
                           for node in root.findall(".//translations//file"))
        visited.update(pending)
        copy_inputs(tree, stage, parts - paths - resources, old_inputs)
        resources.update(parts)
        pending = parts - visited
    for filename in ("xtb_additions.tsv", "windows_legacy_xtb_additions.tsv"):
        with (config / filename).open(encoding="utf-8", newline="") as f:
            bundles.update(row["target_path"] for row in csv.DictReader(f, delimiter="\t"))
    copy_inputs(tree, stage, bundles - paths - resources, old_inputs)
    setup.apply_grd_rebase(ROOT, stage, windows_legacy=True)


def replay(tree, profile, stage):
    entries = apply_series.parse_series(ROOT / "patch_scripts/series/series")
    regular = [(e.apply_root, ROOT / e.patch_path, (ROOT / e.patch_path).read_bytes())
               for e in entries if apply_series.selected(e, {profile})]
    donors = rework.load_donors(DIRECTORY)
    repairs = [(".", DIRECTORY / "repairs" / name, (DIRECTORY / "repairs" / name).read_bytes())
               for _, name in rework.REPAIRS]
    old = rework.load_states(DIRECTORY, profile == "sse2")
    rework.rust_library_inputs(tree, old)
    inputs = {p: values[0] for p, values in old.items()}
    # Keep previously managed targets for older prepared trees, even if a
    # regular patch no longer touches a file on this revision.
    paths = set(old)
    for patch in regular + donors + repairs:
        paths.update(name for name, _ in rework.patch_sections(*patch))
    copy_inputs(tree, stage, paths, inputs)
    before = {p: sha(stage / p) for p in paths}
    rework.apply_layer(stage, regular, paths, paths, rework=False)
    ordinary = {p: sha(stage / p) for p in paths}
    rework.apply_layer(stage, donors, paths, paths, rework=True)
    for (expected, filename), repair in zip(rework.REPAIRS, repairs):
        for name, old_sha in expected.items():
            actual = sha(stage / name)
            if actual != old_sha:
                raise ValueError(f"{filename}: review changed repair input {name}: {old_sha} -> {actual}")
        rework.apply_layer(stage, [repair], paths, paths, rework=False)
    states = {p: (before[p], ordinary[p], sha(stage / p)) for p in paths}
    run_translations(tree, stage, paths, inputs)
    outputs = {("all", p): sha(stage / p) for p in paths if sha(stage / p) != states[p][2]}
    return states, outputs


def columns(states):
    if states is None:
        return ["!"] * 3
    first, mid, last = states
    return [first, "=" if mid == first else mid, "=" if last == mid else last]


def tsv(rows):
    stream = io.StringIO(newline="")
    csv.writer(stream, delimiter="\t", lineterminator="\n").writerows(rows)
    return stream.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-tree", type=environment_path,
                        help=CHROMIUM_SRC_HELP)
    parser.add_argument("--write", action="store_true", help="update the manifests after both replays succeed")
    args = parser.parse_args()
    tree = (args.source_tree or default_chromium_src()).resolve()
    print(f"Chromium source tree: {tree}", flush=True)
    if git(tree, "rev-parse", "HEAD") != git(tree, "rev-parse", f"refs/tags/{THORIUM_VERSION}^{{commit}}"):
        raise ValueError(f"sync Chromium {THORIUM_VERSION} first")
    results = []
    for profile in ("default", "sse2"):
        print(f"Replaying Chromium {THORIUM_VERSION} ({profile})", flush=True)
        with tempfile.TemporaryDirectory(prefix="thorium-rework-refresh-") as directory:
            results.append(replay(tree, profile, Path(directory)))
    (normal, outputs), (sse2, sse2_outputs) = results
    if outputs != sse2_outputs:
        raise ValueError("setup outputs differ between the regular and SSE2 patch series")
    rows = [["path", "input", "thorium", "rework", "sse2_override"]]
    for p in sorted(normal.keys() | sse2.keys()):
        a, b = normal.get(p), sse2.get(p)
        rows.append([p, *columns(a), ",".join(columns(b)) if a != b else ""])
    # Preserve the order of existing setup rows to keep point-release diffs small.
    with (DIRECTORY / "setup-outputs.tsv").open(encoding="utf-8", newline="") as f:
        keys = [(r["profile"], r["path"]) for r in csv.DictReader(f, delimiter="\t")]
    setup_rows = [["profile", "path", "sha256"]]
    for key in [k for k in keys if k in outputs] + sorted(outputs.keys() - set(keys)):
        setup_rows.append([*key, outputs[key]])
    stale = False
    for filename, data in (("file-states.tsv", tsv(rows)), ("setup-outputs.tsv", tsv(setup_rows))):
        path = DIRECTORY / filename
        old = path.read_bytes()
        if rework.normalized(old) != data:
            changed = len(set(data.splitlines()) - set(old.splitlines()))
            print(f"{filename}: stale ({changed} new or changed rows)")
            stale = True
            if args.write:
                rework.publish(path, data, old)
        else:
            print(f"{filename}: current")
    return int(stale and not args.write)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError, setup.SetupError) as exc:
        sys.exit(str(exc))

