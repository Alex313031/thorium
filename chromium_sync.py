#!/usr/bin/env python3

# Copyright (c) 2026 Alex313031 and gz83.

"""Create and prepare Git checkouts for Thorium's Chromium sync workflow."""

import argparse
import ast
import filecmp
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
from typing import Callable, Sequence


CHROMIUM_GIT_URL = "https://chromium.googlesource.com/chromium/src.git"
CHROMIUM_NESTED_CHECKOUTS = (
    (Path("v8"), "V8"),
    (Path("third_party/devtools-frontend/src"), "DevTools"),
    (Path("third_party/ffmpeg"), "FFmpeg"),
)
GCLIENT_TEMPLATE_NAME = "gclient"
HOST_TARGET_OS = {"Linux": "linux", "Darwin": "mac", "Windows": "win"}
# gclient's DEPS_OS_CHOICES, which target_os entries are matched against.
KNOWN_TARGET_OS = frozenset(
    ("android", "chromeos", "fuchsia", "ios", "linux", "mac", "win")
)

# chromium.googlesource.com serves arbitrary commits, but only a full hash can
# be requested as an object; Git cannot ask a remote for an abbreviation.
COMMIT_HASH_PATTERN = re.compile(r"[0-9a-fA-F]{40}\Z")
# Chromium release tags are dotted version numbers, which never name branches.
RELEASE_TAG_PATTERN = re.compile(r"[0-9]+(\.[0-9]+){3}\Z")


class CheckoutError(RuntimeError):
    """A checkout could not be prepared for synchronization."""


def prepare_git_checkout(git: str, checkout: Path) -> None:
    """Leave a checkout detached, with no pending rebase or tracked edits."""
    try:
        git_dir = Path(
            subprocess.check_output(
                [git, "rev-parse", "--absolute-git-dir"],
                cwd=checkout,
                text=True,
            ).strip()
        )
        if (git_dir / "rebase-merge").is_dir() or (
            git_dir / "rebase-apply"
        ).is_dir():
            # --quit clears the operation without restoring an obsolete HEAD
            # or applying an autostash over the revision we are switching to.
            operation = (
                "am" if (git_dir / "rebase-apply" / "applying").exists()
                else "rebase"
            )
            print(f"\n[{checkout}] Clearing unfinished git {operation}", flush=True)
            subprocess.run([git, operation, "--quit"], cwd=checkout, check=True)

        # --reset in gclient only resets tracked files. A named branch can
        # still trigger a rebase onto a DEPS pin, including release commits.
        # Detaching keeps the local branch ref intact and avoids that rebase.
        subprocess.run(
            [git, "checkout", "--detach", "--force", "--quiet", "HEAD"],
            cwd=checkout,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise CheckoutError(f"could not prepare {checkout}: {error}") from error


def capture(command: Sequence[str], cwd: Path) -> str:
    """Run a command that is expected to succeed and return its stdout."""
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as error:
        raise CheckoutError(f"could not run {command[0]}: {error}") from error
    except subprocess.CalledProcessError as error:
        details = (error.stderr or "").strip()
        raise CheckoutError(
            f"command failed with exit code {error.returncode}: "
            f"{subprocess.list2cmdline(command)}"
            + (f": {details}" if details else "")
        ) from error
    return completed.stdout


def is_shallow_checkout(git: str, checkout: Path) -> bool:
    """Return whether a checkout was created without full Git history."""
    return (
        capture([git, "rev-parse", "--is-shallow-repository"], checkout).strip()
        == "true"
    )


def local_revision_ref(git: str, checkout: Path, revision: str) -> str | None:
    """Return a local ref or revision that already resolves to a commit."""
    candidates = (
        (revision,)
        if revision.startswith("refs/")
        else (f"refs/tags/{revision}", revision)
    )
    for candidate in candidates:
        try:
            completed = subprocess.run(
                [git, "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}"],
                cwd=checkout,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        except OSError as error:
            raise CheckoutError(f"could not run {git}: {error}") from error
        if completed.returncode == 0 and completed.stdout.strip():
            return candidate
    return None


def attempt(command: Sequence[str], cwd: Path) -> bool:
    """Run a command that is allowed to fail, streaming its output."""
    printable = (
        subprocess.list2cmdline(command) if os.name == "nt" else shlex.join(command)
    )
    print(f"\n[{cwd}] {printable}", flush=True)
    try:
        return subprocess.run(command, cwd=cwd).returncode == 0
    except OSError as error:
        raise CheckoutError(f"could not run {printable}: {error}") from error


def local_ref_for(remote_ref: str, remote: str) -> str | None:
    """Return where a remote ref is stored locally, or None for FETCH_HEAD."""
    if remote_ref.startswith("refs/tags/"):
        return remote_ref
    if remote_ref.startswith("refs/heads/"):
        return f"refs/remotes/{remote}/{remote_ref[len('refs/heads/') :]}"
    # Refs such as refs/branch-heads/* have no conventional local name.
    return None


def revision_candidates(
    revision: str,
    remote: str,
) -> tuple[tuple[str, str | None], ...]:
    """Return ordered (remote ref, local ref) pairs to try for a revision.

    Resolving a revision up front with ls-remote is not an option: Chromium
    advertises so many refs that one ls-remote takes over a minute even when
    given an exact pattern. A fetch of an explicit refspec is prefix-filtered
    by protocol v2 instead, so a wrong guess fails in well under a second.
    Ordering by revision shape means the usual tags and branches hit first.
    """
    if revision.startswith("refs/"):
        return ((revision, local_ref_for(revision, remote)),)
    if COMMIT_HASH_PATTERN.match(revision):
        return ((revision, None),)
    tag = (f"refs/tags/{revision}", f"refs/tags/{revision}")
    branch = (f"refs/heads/{revision}", f"refs/remotes/{remote}/{revision}")
    return (tag, branch) if RELEASE_TAG_PATTERN.match(revision) else (branch, tag)


def fetch_revision(
    git: str,
    checkout: Path,
    revision: str,
    *,
    shallow: bool,
    run: Callable[[Sequence[str], Path], None],
    remote: str = "origin",
) -> str:
    """Fetch a single revision and return the ref to check out.

    With shallow=True only one commit is downloaded, so a checkout never needs
    the full Chromium history to build one release.
    """
    depth = ["--depth=1"] if shallow else []
    candidates = revision_candidates(revision, remote)
    for index, (remote_ref, local_ref) in enumerate(candidates):
        refspec = remote_ref if local_ref is None else f"+{remote_ref}:{local_ref}"
        command = [git, "fetch", *depth, "--force", remote, refspec]
        if index == len(candidates) - 1:
            # Let the last attempt report the real failure, whatever it is.
            run(command, checkout)
        elif not attempt(command, checkout):
            print(
                f"\n{remote} has no {remote_ref}; trying "
                f"{candidates[index + 1][0]} instead.",
                flush=True,
            )
            continue
        return local_ref or "FETCH_HEAD"
    raise CheckoutError(f"could not fetch revision '{revision}' from {remote}")


def checkout_revision(
    git: str,
    checkout: Path,
    ref: str,
    run: Callable[[Sequence[str], Path], None],
) -> None:
    """Detach a checkout onto a ref, discarding tracked edits."""
    run([git, "checkout", "--detach", "--force", ref], checkout)


def require_checkout(path: Path, description: str) -> None:
    if not path.is_dir():
        raise CheckoutError(f"{description} directory does not exist: {path}")
    if not (path / ".git").exists():
        raise CheckoutError(f"{description} is not a Git checkout: {path}")


def host_target_os() -> str:
    try:
        return HOST_TARGET_OS[platform.system()]
    except KeyError as error:
        raise CheckoutError(
            f"no gclient target_os is known for host {platform.system()}"
        ) from error


def resolve_target_os(values: Sequence[str] | None) -> tuple[str, ...]:
    if not values:
        return (host_target_os(),)
    names: list[str] = []
    for value in values:
        for name in value.split(","):
            name = name.strip().lower()
            if name and name not in names:
                names.append(name)
    if not names:
        raise CheckoutError("--target-os requires at least one operating system")
    unknown = sorted(set(names) - KNOWN_TARGET_OS)
    if unknown:
        raise CheckoutError(
            f"unknown --target-os value(s): {', '.join(unknown)}; choose from "
            f"{', '.join(sorted(KNOWN_TARGET_OS))}"
        )
    return tuple(names)


def render_gclient_spec(template: Path, target_os: Sequence[str]) -> str:
    """Return the repository's gclient template with target_os replaced.

    Everything else in the template, including the solution list and
    target_cpu, is reproduced verbatim so the committed file stays the single
    place that describes Thorium's Chromium solution.
    """
    if template.is_symlink() or not template.is_file():
        raise CheckoutError(
            f"gclient template must be a regular file: {template}"
        )
    try:
        contents = template.read_bytes()
        tree = ast.parse(contents, filename=str(template))
    except (OSError, SyntaxError, ValueError) as error:
        raise CheckoutError(f"could not parse {template}: {error}") from error

    assignments = [
        statement
        for statement in tree.body
        if isinstance(statement, ast.Assign)
        for target in statement.targets
        if isinstance(target, ast.Name)
        and target.id in ("solutions", "target_os")
    ]
    names = {
        target.id
        for statement in assignments
        for target in statement.targets
        if isinstance(target, ast.Name)
    }
    if "solutions" not in names:
        raise CheckoutError(f"{template} has no solutions assignment")

    literal = "[ " + ", ".join(f'"{name}"' for name in target_os) + " ]"
    target_os_values = [
        statement.value
        for statement in assignments
        for target in statement.targets
        if isinstance(target, ast.Name) and target.id == "target_os"
    ]
    if len(target_os_values) > 1:
        raise CheckoutError(
            f"target_os is assigned more than once in {template}"
        )
    if not target_os_values:
        newline = b"\r\n" if b"\r\n" in contents else b"\n"
        suffix = b"" if contents.endswith(newline) else newline
        return (
            contents + suffix + f"target_os = {literal}".encode("utf-8") + newline
        ).decode("utf-8")

    # ast reports positions as UTF-8 byte offsets, so splice on bytes.
    line_starts = [0]
    for line in contents.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))
    value = target_os_values[0]
    start = line_starts[value.lineno - 1] + value.col_offset
    end = line_starts[value.end_lineno - 1] + value.end_col_offset
    return (
        contents[:start] + literal.encode("utf-8") + contents[end:]
    ).decode("utf-8")


def require_absent_gclient(gclient_file: Path) -> None:
    if os.path.lexists(gclient_file):
        raise CheckoutError(
            f"refusing to overwrite an existing Chromium solution: "
            f"{gclient_file}; remove it or choose another --chromium-src"
        )


def write_gclient_spec(gclient_file: Path, spec: str) -> None:
    require_absent_gclient(gclient_file)
    try:
        gclient_file.parent.mkdir(parents=True, exist_ok=True)
        gclient_file.write_text(spec, encoding="utf-8")
    except OSError as error:
        raise CheckoutError(f"failed to write {gclient_file}: {error}") from error
    print(f"\nWrote Chromium solution: {gclient_file}")


def require_empty_target(chromium_src: Path) -> None:
    """Refuse to download over anything that already exists."""
    if chromium_src.name != "src":
        raise CheckoutError(
            f"a new Chromium checkout path must end in 'src': {chromium_src}"
        )
    if chromium_src.is_symlink():
        raise CheckoutError(
            f"Chromium source path is a symbolic link: {chromium_src}"
        )
    if os.path.lexists(chromium_src):
        if not chromium_src.is_dir():
            raise CheckoutError(
                f"Chromium source path is not a directory: {chromium_src}"
            )
        try:
            if any(chromium_src.iterdir()):
                raise CheckoutError(
                    f"Chromium source directory is not empty: {chromium_src}; "
                    "remove it or choose another --chromium-src to avoid "
                    "overwriting an existing checkout"
                )
        except OSError as error:
            raise CheckoutError(
                f"could not read {chromium_src}: {error}"
            ) from error


def create_checkout(
    git: str,
    chromium_src: Path,
    revision: str,
    *,
    shallow: bool,
    run: Callable[[Sequence[str], Path], None],
) -> None:
    """Create a Chromium checkout holding only the selected revision."""
    try:
        chromium_src.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise CheckoutError(f"failed to create {chromium_src}: {error}") from error
    # init.defaultBranch silences Git's hint without requiring a modern
    # "git init -b"; unknown configuration keys are ignored.
    run([git, "-c", "init.defaultBranch=main", "init", "--quiet"], chromium_src)
    run([git, "remote", "add", "origin", CHROMIUM_GIT_URL], chromium_src)
    checkout_revision(
        git,
        chromium_src,
        fetch_revision(git, chromium_src, revision, shallow=shallow, run=run),
        run,
    )


def sync_dependencies(
    git: str,
    gclient: str,
    chromium_src: Path,
    *,
    shallow: bool,
    run: Callable[[Sequence[str], Path], None],
) -> None:
    """Synchronize dependencies and run Chromium's hooks."""
    print("\ngclient sync", flush=True)
    run(sync_command(gclient, shallow=shallow), chromium_src)
    run([git, "clean", "-ffd"], chromium_src)

    print("\ngclient runhooks", flush=True)
    run([gclient, "runhooks"], chromium_src)


def download_checkout(
    git: str,
    gclient: str,
    chromium_src: Path,
    thorium_root: Path,
    revision: str,
    target_os: Sequence[str],
    *,
    shallow: bool,
    run: Callable[[Sequence[str], Path], None],
    banner: str | None = None,
) -> None:
    """Create a new Chromium checkout at one revision and prepare it.

    Nothing is printed or written until every precondition passes, so a
    rejected download cannot be mistaken for one that started, and can never
    damage an existing checkout.
    """
    spec = render_gclient_spec(
        thorium_root / GCLIENT_TEMPLATE_NAME, target_os
    )
    require_empty_target(chromium_src)
    gclient_file = chromium_src.parent / ".gclient"
    require_absent_gclient(gclient_file)

    if banner:
        print(f"\n{banner}")
    print(f"\nDownloading Chromium {revision} into {chromium_src}")
    print(f"target_os: {', '.join(target_os)}")
    if shallow:
        print(
            "Only the selected revision is fetched; this checkout will have "
            "no Git history."
        )
    else:
        print(
            "Cloning the complete Chromium history; this takes far longer and "
            "far more disk space than a single revision."
        )

    write_gclient_spec(gclient_file, spec)
    try:
        create_checkout(git, chromium_src, revision, shallow=shallow, run=run)
        sync_dependencies(git, gclient, chromium_src, shallow=shallow, run=run)
        for relative_path, description in CHROMIUM_NESTED_CHECKOUTS:
            require_checkout(chromium_src / relative_path, description)
    except (CheckoutError, KeyboardInterrupt):
        # A partial download is not resumable: a download only ever writes to
        # an empty directory, so say how to get back to a usable state.
        print(
            f"\nThe download did not finish. Remove {chromium_src} and "
            f"{gclient_file} before downloading again.",
            file=sys.stderr,
            flush=True,
        )
        raise

    print(f"\nChromium tree is checked out at: {revision}")


def sync_command(gclient: str, *, shallow: bool) -> list[str]:
    """Build the gclient sync command used by the Thorium workflow.

    Shallow checkouts omit --with_branch_heads and --with_tags because those
    refspecs download the history that --no-history exists to avoid.
    """
    command = [gclient, "sync"]
    if shallow:
        command.append("--no-history")
    else:
        command.extend(("--with_branch_heads", "--with_tags"))
    command.extend(
        ("--force", "--reset", "--nohooks", "--delete_unversioned_trees")
    )
    return command


def _clean_widevine_directory(overlay: Path, destination: Path) -> int:
    """Compare only the files supplied by setup, without following redirects."""
    if not overlay.is_dir() or not destination.is_dir():
        return 0
    if overlay.resolve() != overlay or destination.resolve() != destination:
        return 0
    if os.path.lexists(destination / ".git"):
        return 0

    removed = 0
    for source in overlay.iterdir():
        target = destination / source.name
        if source.name == ".git" or source.is_symlink() or target.is_symlink():
            continue
        if source.is_dir():
            count = _clean_widevine_directory(source, target)
            if count and not any(target.iterdir()):
                target.rmdir()
            removed += count
        elif source.is_file() and target.is_file() and not source.samefile(target):
            if not filecmp.cmp(source, target, shallow=False):
                print(f"Keeping non-matching Widevine file: {target}")
                continue
            target.unlink()
            removed += 1
    return removed


def clean_widevine_overlays(
    git: str, chromium_src: Path, thorium_root: Path
) -> int:
    """Remove unchanged setup.py copies from uninitialized Widevine gitlinks."""
    # git clean skips the contents of these gitlinks. The setup manifest may
    # already be gone with out/thorium, so compare against both copy sources.
    chromium_src = chromium_src.resolve()
    thorium_root = thorium_root.expanduser().resolve()
    cdm = "third_party/widevine/cdm"
    modules = [f"{cdm}/{os_name}" for os_name in ("chromeos", "linux", "mac", "win")]
    entries = capture([git, "ls-tree", "-z", "HEAD", "--", *modules], chromium_src)
    removed = 0
    for entry in entries.split("\0"):
        metadata, _, name = entry.partition("\t")
        if name not in modules or not metadata.startswith("160000 commit "):
            continue
        for layer in ("src", "arm"):
            removed += _clean_widevine_directory(
                thorium_root / layer / name, chromium_src / name
            )
    if removed:
        print(f"Removed {removed} Thorium Widevine overlay files")
    return removed


def prepare_dependencies(
    gclient: str,
    git: str,
    chromium_src: Path,
    run: Callable[[Sequence[str], Path], None],
    *,
    thorium_root: Path | None = None,
) -> None:
    """Prepare existing Git dependencies of the selected Chromium revision."""
    if thorium_root is not None:
        clean_widevine_overlays(git, chromium_src, thorium_root)
    print("\nPreparing dependency checkouts for gclient sync", flush=True)
    run(
        [
            gclient,
            "recurse",
            "--scm=git",
            sys.executable,
            str(Path(__file__).resolve()),
            git,
            str(chromium_src),
        ],
        chromium_src,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("git", help="Git executable")
    parser.add_argument("chromium_src", type=Path, help="Chromium src directory")
    args = parser.parse_args()
    checkout = Path.cwd().resolve()
    chromium_src = args.chromium_src.resolve()
    # gclient recurse also visits the solution itself and any other solutions.
    # Missing Git checkouts are left for sync to create; never operate on their
    # parent repository by letting Git search upwards for a .git directory.
    if (
        checkout == chromium_src
        or not checkout.is_relative_to(chromium_src)
        or not (checkout / ".git").exists()
    ):
        return 0
    try:
        prepare_git_checkout(args.git, checkout)
    except CheckoutError as error:
        print(f"{Path(__file__).name}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
