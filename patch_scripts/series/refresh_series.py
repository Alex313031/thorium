#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.
"""Refresh Thorium patch hunks against the ordered patch series.

The script applies the series to temporary Git indexes only. It never modifies
the Chromium worktree or the Chromium real index. For each selected patch, it
exports the temporary tree delta produced by that single series entry and
compares it with the existing patch file.
"""

import argparse
import itertools
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from infra.paths import (
    CHROMIUM_SRC_HELP,
    THORIUM_ROOT_HELP,
    default_chromium_src,
    default_thorium_root,
    environment_path,
)
from patch_scripts.series import apply_series


def run_git(
    apply_dir: Path,
    args: list[str],
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(apply_dir), *args],
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )


def git_text(apply_dir: Path, args: list[str], env: dict[str, str]) -> str:
    result = run_git(apply_dir, args, env)
    if result.returncode != 0:
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        raise RuntimeError(f"git {' '.join(args)} failed in {apply_dir}")
    return result.stdout.strip()


def patch_has_mail_header(path: Path) -> bool:
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        return line.startswith("From ") or line.startswith("Subject:")
    return False


def patch_diff(apply_dir: Path, before_tree: str, after_tree: str, env: dict[str, str]) -> str:
    result = run_git(
        apply_dir,
        [
            "diff",
            "--binary",
            "--relative",
            "--src-prefix=a/",
            "--dst-prefix=b/",
            before_tree,
            after_tree,
        ],
        env,
    )
    if result.returncode != 0:
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        raise RuntimeError(f"git diff failed in {apply_dir}")
    return result.stdout


def write_patch(path: Path, diff_text: str) -> None:
    if diff_text and not diff_text.endswith("\n"):
        diff_text += "\n"
    path.write_text(diff_text, encoding="utf-8", newline="\n")


def normalized_patch_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text and not text.endswith("\n"):
        text += "\n"
    return text


def listed_patch_paths(entries: list[apply_series.SeriesEntry]) -> set[str]:
    return {entry.patch_path.replace("\\", "/") for entry in entries}


def other_patch_paths(thorium_root: Path) -> set[str]:
    return {
        path.relative_to(thorium_root).as_posix()
        for path in (thorium_root / "other").rglob("*.patch")
    }


def refresh_allowed(
    entry: apply_series.SeriesEntry,
    requested_condition: str | None,
    all_conditions: bool,
) -> bool:
    if all_conditions:
        return True
    if requested_condition is None:
        return not entry.conditions
    return requested_condition in entry.conditions


def variant_context_entries(
    entries: list[apply_series.SeriesEntry],
    source_tree: Path,
) -> list[apply_series.SeriesEntry]:
    """Keep each target repository's prefix through its last variant patch."""
    roots: dict[Path, Path] = {}

    def repo_root(entry: apply_series.SeriesEntry) -> Path:
        apply_dir = (source_tree / entry.apply_root).resolve()
        if apply_dir not in roots:
            roots[apply_dir] = Path(
                apply_series.git_output(apply_dir, ["rev-parse", "--show-toplevel"])
            ).resolve()
        return roots[apply_dir]

    last_target = {
        repo_root(entry): index
        for index, entry in enumerate(entries)
        if entry.conditions
    }
    if not last_target:
        return []
    return [
        entry
        for index, entry in enumerate(entries[:max(last_target.values()) + 1])
        if index <= last_target.get(repo_root(entry), -1)
    ]


def apply_patches(apply_dir: Path, patches: list[Path], env: dict[str, str]) -> bool:
    command = apply_series.git_apply_command(apply_dir, patches[0], ["--cached"])
    command.extend(str(patch) for patch in patches[1:])
    result = subprocess.run(
        command, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True
    )
    if result.returncode == 0:
        return True
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    return False


def main(argv: list[str]) -> int:
    default_root = default_thorium_root()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--thorium-root",
        type=environment_path,
        default=default_root,
        help=THORIUM_ROOT_HELP,
    )
    parser.add_argument(
        "--source-tree",
        type=environment_path,
        default=None,
        help=CHROMIUM_SRC_HELP,
    )
    parser.add_argument(
        "--series",
        type=environment_path,
        default=Path("patch_scripts/series/series"),
    )
    parser.add_argument(
        "--condition",
        action="append",
        default=[],
        help="Enable one conditional entry, e.g. raspi or sse2.",
    )
    parser.add_argument(
        "--all-conditions",
        action="store_true",
        help="Refresh every series entry, including all conditional variants.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Overwrite drifted patch files. Dry-run is the default.",
    )
    args = parser.parse_args(argv)
    if len(args.condition) > 1:
        parser.error("only one --condition value is supported per run")
    if args.condition and args.all_conditions:
        parser.error("--condition and --all-conditions cannot be used together")
    if args.all_conditions and args.write:
        parser.error("--all-conditions cannot be combined with --write")

    thorium_root = args.thorium_root.resolve()
    source_tree = (args.source_tree or default_chromium_src()).resolve()
    series_path = args.series if args.series.is_absolute() else thorium_root / args.series

    requested_condition = args.condition[0].lower() if args.condition else None
    try:
        all_entries = apply_series.parse_series(series_path)
        apply_series.validate_conditions(
            all_entries, {requested_condition} if requested_condition is not None else set()
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    unlisted = sorted(other_patch_paths(thorium_root) - listed_patch_paths(all_entries))
    if unlisted:
        for patch_path in unlisted:
            print(f"error: patch is not listed in series: {patch_path}", file=sys.stderr)
        return 2

    if args.all_conditions:
        entries = all_entries
    elif requested_condition is not None:
        enabled_conditions = {requested_condition}
        entries = [
            entry
            for entry in all_entries
            if not entry.conditions or apply_series.selected(entry, enabled_conditions)
        ]
    else:
        entries = [entry for entry in all_entries if not entry.conditions]

    errors = apply_series.validate_entries(entries, thorium_root, source_tree)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2

    skipped_context = 0
    if requested_condition is not None:
        try:
            needed_entries = variant_context_entries(entries, source_tree)
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        skipped_context = len(entries) - len(needed_entries)
        entries = needed_entries

    changed = 0
    skipped_headers = 0
    clean = 0
    context_only = 0

    with tempfile.TemporaryDirectory(prefix="thorium-refresh-index-") as temp:
        temp_dir = Path(temp)
        indexes: dict[str, Path] = {}
        envs: dict[Path, dict[str, str]] = {}

        groups = itertools.groupby(
            entries,
            key=lambda entry: (
                entry.apply_root,
                refresh_allowed(entry, requested_condition, args.all_conditions),
            ),
        )
        for (apply_root, refresh), group in groups:
            apply_dir = (source_tree / apply_root).resolve()
            env = apply_series.prepare_temp_index(apply_dir, temp_dir, indexes, envs)
            if not refresh:
                context = list(group)
                print(f"context: {len(context)} patch(es) in {apply_root}", flush=True)
                # Bound command length on Windows while sharing Git's index
                # read/write across each batch. Preserve series order.
                for start in range(0, len(context), 32):
                    batch = context[start:start + 32]
                    patches = [(thorium_root / entry.patch_path).resolve() for entry in batch]
                    if not apply_patches(apply_dir, patches, env):
                        print(
                            "failed context batch: " + ", ".join(entry.patch_path for entry in batch),
                            file=sys.stderr,
                        )
                        return 1
                context_only += len(context)
                continue

            for entry in group:
                patch = (thorium_root / entry.patch_path).resolve()
                label = (
                    f"{apply_root}: {entry.patch_path}"
                    if apply_root != "."
                    else entry.patch_path
                )
                print(f"scan: {label}", flush=True)
                mail_header = patch_has_mail_header(patch)
                before_tree = git_text(apply_dir, ["write-tree"], env)

                if not apply_patches(apply_dir, [patch], env):
                    print(f"failed: {label}", file=sys.stderr)
                    return 1

                if mail_header:
                    skipped_headers += 1
                    print(f"skip mail-style patch: {label}")
                    continue

                after_tree = git_text(apply_dir, ["write-tree"], env)
                diff_text = patch_diff(apply_dir, before_tree, after_tree, env)
                if normalized_patch_text(patch) == diff_text:
                    clean += 1
                    continue

                changed += 1
                action = "update" if args.write else "would update"
                print(f"{action}: {label}")

                if args.write:
                    if not diff_text:
                        print(f"error: refreshed diff is empty for {label}", file=sys.stderr)
                        return 1
                    write_patch(patch, diff_text)

    print(
        f"summary: {'updated' if args.write else 'would update'} {changed} patch(es); "
        f"{clean} clean; {context_only} context-only; "
        f"{skipped_context} unrelated context skipped; "
        f"{skipped_headers} skipped mail-style patch(es)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
