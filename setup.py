#!/usr/bin/env python3

# Copyright (c) 2026 Alex313031 and gz83.

"""Copy Thorium overlays and apply its patch series to Chromium."""

import argparse
import dataclasses
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Sequence

from infra.resource_aliases import ResourceAliasError, resource_alias_copies

from infra.paths import (
    CHROMIUM_SRC_HELP,
    THORIUM_ROOT_HELP,
    default_chromium_src,
    default_thorium_root,
    environment_path,
)


EXIT_FAILURE = 111
OVERLAY_COMPONENTS = ("chrome", "components", "content", "third_party", "ui")
PAK_METADATA_FILES = ("README.chromium", "LICENSE", "OWNERS")
GRD_SYNC_CONFIG_OPTIONS = (
    ("--file-allowlist", "file_allowlist.csv"),
    ("--message-allowlist", "message_allowlist.csv"),
    ("--feature-message-ownership", "feature_patch_message_ownership.csv"),
)
SETUP_MANIFEST_NAME = ".thorium-setup-files.json"
SETUP_MANIFEST_VERSION = 1


@dataclasses.dataclass(frozen=True)
class CopyPlan:
    files: tuple[tuple[Path, Path], ...] = ()
    directories: tuple[tuple[Path, Path], ...] = ()


class SetupError(RuntimeError):
    """An expected setup or copy failure."""


def pak_source(thorium_root: Path, profile: str) -> Path:
    filename = "pak_arm64" if profile == "raspi" else "pak"
    return thorium_root / "pak_src" / "binaries" / filename


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Copy Thorium files and patches over the Chromium tree.",
        epilog=(
            "Select the target OS, CPU and SIMD profile in args.gn. "
            "For optional optimized LLVM builds on x86-64 Linux, run "
            "infra/build_llvm.py --chromium-src PATH before building. "
            "Restore a clean Chromium tree "
            "with version.py before switching setup profiles."
        ),
    )
    parser.add_argument(
        "--chromium-src",
        type=environment_path,
        default=default_chromium_src(),
        metavar="PATH",
        help=CHROMIUM_SRC_HELP,
    )
    parser.add_argument(
        "--thorium-root",
        type=environment_path,
        default=default_thorium_root(),
        metavar="PATH",
        help=THORIUM_ROOT_HELP,
    )
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument(
        "--raspi",
        "--arm64",
        action="store_const",
        const="raspi",
        dest="profile",
        help="copy ARM64 PAK/Widevine files and apply Raspberry Pi patches",
    )
    profiles.add_argument(
        "--sse2",
        action="store_const",
        const="sse2",
        dest="profile",
        help="apply SSE2-specific source patches",
    )
    parser.add_argument(
        "--windows-legacy", action="store_true",
        help="apply Windows x86/x64 REWORK patches and copy the prebuilt winwrap libraries "
             "(THORIUM_WINWRAP_DIR overrides their location)",
    )
    parser.set_defaults(profile="default")
    return parser.parse_args(argv)


def run(command: Sequence[str], cwd: Path) -> None:
    printable = (
        subprocess.list2cmdline(command) if os.name == "nt" else shlex.join(command)
    )
    print(f"\n[{cwd}] {printable}", flush=True)
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except OSError as error:
        raise SetupError(f"could not run {printable}: {error}") from error
    except subprocess.CalledProcessError as error:
        raise SetupError(
            f"command failed with exit code {error.returncode}: {printable}"
        ) from error


def require_directory(path: Path, description: str) -> None:
    if not path.is_dir():
        raise SetupError(f"{description} directory does not exist: {path}")


def require_checkout(path: Path, description: str) -> None:
    require_directory(path, description)
    if not (path / ".git").exists():
        raise SetupError(f"{description} is not a Git checkout: {path}")


def require_file(path: Path, description: str) -> None:
    if not path.is_file():
        raise SetupError(f"{description} does not exist: {path}")


def copy_file(source: Path, destination: Path) -> None:
    require_file(source, "source file")
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Copying {source} -> {destination}")
    try:
        # Keep executable mode bits, but refresh the destination timestamp so
        # Ninja observes an overlaid source file as changed.
        shutil.copy(source, destination)
    except OSError as error:
        raise SetupError(
            f"failed to copy {source} to {destination}: {error}"
        ) from error


def copy_tree(source: Path, destination: Path) -> None:
    require_directory(source, "source")
    print(f"Copying directory {source} -> {destination}")
    try:
        shutil.copytree(
            source,
            destination,
            copy_function=shutil.copy,
            dirs_exist_ok=True,
        )
    except OSError as error:
        raise SetupError(
            f"failed to copy {source} to {destination}: {error}"
        ) from error


def remove_file(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    print(f"Removing {path}")
    try:
        path.unlink()
    except PermissionError:
        try:
            path.chmod(stat.S_IWRITE)
            path.unlink()
        except OSError as error:
            raise SetupError(f"failed to remove {path}: {error}") from error
    except OSError as error:
        raise SetupError(f"failed to remove {path}: {error}") from error


def read_art(path: Path) -> None:
    require_file(path, "ASCII art")
    try:
        print(f"\n{path.read_text(encoding='utf-8')}")
    except (OSError, UnicodeError) as error:
        raise SetupError(f"failed to read {path}: {error}") from error


def base_copy_plan(
    thorium_root: Path, chromium_src: Path, profile: str, windows_legacy: bool = False
) -> CopyPlan:
    output = chromium_src / "out" / "thorium"
    files = [
        (pak_source(thorium_root, profile), output / "pak"),
        (
            thorium_root / "src/chrome/app/theme/chromium/win/chromium.ico",
            output / "thorium.ico",
        ),
        (
            thorium_root / "src/chrome/app/theme/chromium/product_logo.svg",
            output / "thorium.svg",
        ),
        (
            thorium_root / "infra/portable/launchers/linux-temp-profile.py",
            chromium_src / "chrome/installer/linux/common/thorium/temp_profile.py",
        ),
    ]
    try:
        files.extend(resource_alias_copies(thorium_root, chromium_src))
    except ResourceAliasError as error:
        raise SetupError(str(error)) from error
    if windows_legacy:
        configured = os.environ.get("THORIUM_WINWRAP_DIR")
        prebuilt = (
            environment_path(configured) if configured
            else chromium_src.parent / "win" / "winwrap" / "45c855e" / "8254f4cd2f"
        )
        destination = chromium_src / "third_party" / "winwrap"
        for arch in ("x86", "x64"):
            library = Path(arch) / "winwrap.lib"
            files.append((prebuilt / library, destination / library))
    pak_metadata = chromium_src / "third_party" / "pak"
    files.extend(
        (thorium_root / "pak_src" / filename, pak_metadata / filename)
        for filename in PAK_METADATA_FILES
    )
    directories = [
        (thorium_root / "src" / component, chromium_src / component)
        for component in OVERLAY_COMPONENTS
    ]
    directories.append((thorium_root / "pak_src" / "binaries" / "pak-win", output))
    return CopyPlan(files=tuple(files), directories=tuple(directories))


def raspi_copy_plan(thorium_root: Path, chromium_src: Path) -> CopyPlan:
    return CopyPlan(
        directories=(
            (
                thorium_root / "arm" / "third_party" / "widevine",
                chromium_src / "third_party" / "widevine",
            ),
        ),
    )


def validate_copy_plan(plan: CopyPlan, description: str) -> None:
    for source, _ in plan.files:
        require_file(source, f"{description} file")
    for source, _ in plan.directories:
        require_directory(source, f"{description} directory")


def copy_plan_destinations(plan: CopyPlan) -> set[Path]:
    destinations = {destination for _, destination in plan.files}
    for source, destination in plan.directories:
        for source_file in source.rglob("*"):
            if source_file.is_file():
                destinations.add(destination / source_file.relative_to(source))
    return destinations


def is_managed_relative_path(parts: tuple[str, ...]) -> bool:
    return bool(parts) and (
        parts[0] in OVERLAY_COMPONENTS
        or parts[:4] == ("android_webview", "nonembedded", "java", "res_icon")
        or parts[:2] == ("out", "thorium")
    )


def managed_relative_path(chromium_src: Path, destination: Path) -> str:
    try:
        relative = destination.relative_to(chromium_src)
    except ValueError as error:
        raise SetupError(
            f"setup destination is outside the Chromium tree: {destination}"
        ) from error
    if not is_managed_relative_path(relative.parts):
        raise SetupError(f"setup destination is outside managed roots: {destination}")
    return relative.as_posix()


def validate_manifest_entry(value: object) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise SetupError(f"invalid setup manifest path: {value!r}")
    relative = PurePosixPath(value)
    if relative.is_absolute() or any(
        part in ("", ".", "..") for part in relative.parts
    ):
        raise SetupError(f"invalid setup manifest path: {value!r}")
    if not is_managed_relative_path(relative.parts):
        raise SetupError(f"setup manifest path is outside managed roots: {value}")
    return relative.as_posix()


def read_setup_manifest(path: Path) -> set[str]:
    if not path.exists():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SetupError(f"failed to read setup manifest {path}: {error}") from error
    if not isinstance(data, dict) or data.get("version") != SETUP_MANIFEST_VERSION:
        raise SetupError(f"unsupported setup manifest format: {path}")
    files = data.get("files")
    if not isinstance(files, list):
        raise SetupError(f"invalid setup manifest file list: {path}")
    validated = {validate_manifest_entry(value) for value in files}
    if len(validated) != len(files):
        raise SetupError(f"duplicate paths in setup manifest: {path}")
    return validated


def write_setup_manifest(path: Path, files: set[str]) -> None:
    payload = {
        "version": SETUP_MANIFEST_VERSION,
        "files": sorted(files),
    }
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            encoding="utf-8",
            newline="\n",
            delete=False,
        ) as output:
            temporary = Path(output.name)
            json.dump(payload, output, indent=2)
            output.write("\n")
        os.replace(temporary, path)
        temporary = None
    except OSError as error:
        raise SetupError(f"failed to write setup manifest {path}: {error}") from error
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def existing_parent(path: Path) -> Path:
    current = path
    while not current.exists() and current != current.parent:
        current = current.parent
    return current if current.is_dir() else current.parent


def git_root_for_path(path: Path) -> Path:
    anchor = existing_parent(path.parent).resolve()
    for candidate in (anchor, *anchor.parents):
        if (candidate / ".git").exists():
            return candidate
    raise SetupError(f"could not locate the Git checkout for {path}")


def path_batches(paths: Sequence[str], size_limit: int = 16_000) -> list[list[str]]:
    batches: list[list[str]] = []
    current: list[str] = []
    current_size = 0
    for path in paths:
        path_size = len(os.fsencode(path)) + 1
        if current and current_size + path_size > size_limit:
            batches.append(current)
            current = []
            current_size = 0
        current.append(path)
        current_size += path_size
    if current:
        batches.append(current)
    return batches


def clean_repository_files(
    git: str, repository: Path, files: dict[str, Path]
) -> None:
    for batch in path_batches(sorted(files)):
        pathspecs = [f":(literal){path}" for path in batch]
        try:
            result = subprocess.run(
                [git, "-C", str(repository), "ls-files", "-z", "--", *pathspecs],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except (OSError, subprocess.CalledProcessError) as error:
            raise SetupError(
                f"could not inspect stale files in {repository}: {error}"
            ) from error
        tracked = {
            os.fsdecode(path)
            for path in result.stdout.split(b"\0")
            if path
        }
        tracked_pathspecs = [
            f":(literal){path}" for path in batch if path in tracked
        ]
        if tracked_pathspecs:
            run(
                [
                    git,
                    "restore",
                    "--source=HEAD",
                    "--worktree",
                    "--",
                    *tracked_pathspecs,
                ],
                repository,
            )
        for path in batch:
            if path not in tracked:
                remove_file(files[path])


def clean_stale_managed_files(
    chromium_src: Path, previous: set[str], current: set[str]
) -> None:
    stale = sorted(previous - current)
    if not stale:
        return
    git = shutil.which("git")
    if git is None:
        raise SetupError("required command 'git' was not found in PATH")
    print("\nCleaning files no longer published by setup.py")

    repositories: dict[Path, dict[str, Path]] = {}
    for relative in stale:
        parts = PurePosixPath(relative).parts
        destination = chromium_src.joinpath(*parts)
        if parts[:2] == ("out", "thorium"):
            remove_file(destination)
            continue
        repository = git_root_for_path(destination)
        try:
            repository_relative = destination.relative_to(repository).as_posix()
        except ValueError as error:
            raise SetupError(
                f"managed path is outside its Git checkout: {destination}"
            ) from error
        repositories.setdefault(repository, {})[repository_relative] = destination

    for repository, files in repositories.items():
        clean_repository_files(git, repository, files)


def execute_copy_plan(plan: CopyPlan) -> None:
    for source, destination in plan.directories:
        copy_tree(source, destination)
    for source, destination in plan.files:
        copy_file(source, destination)


def apply_patch_series(
    thorium_root: Path, chromium_src: Path, profile: str, windows_legacy: bool = False
) -> None:
    script = thorium_root / "patch_scripts" / "series" / "apply_series.py"
    command = [
        sys.executable,
        str(script),
        "--thorium-root",
        str(thorium_root),
        "--source-tree",
        str(chromium_src),
        "--apply",
    ]
    if profile != "default":
        command.extend(("--condition", profile))
    if windows_legacy:
        command.extend(("--condition", "windows-legacy"))
    print("\nApplying Thorium patch series")
    run(command, thorium_root)


def apply_grd_rebase(
    thorium_root: Path, chromium_src: Path, windows_legacy: bool = False,
) -> None:
    grd_rebase = thorium_root / "patch_scripts" / "grd_rebase"
    config = grd_rebase / "config"
    sync_script = grd_rebase / "sync_grd_strings.py"
    merge_script = grd_rebase / "merge_thorium_xtb.py"

    profile_args = ["--windows-legacy"] if windows_legacy else []
    command = [sys.executable, str(sync_script), str(chromium_src), *profile_args]
    for option, filename in GRD_SYNC_CONFIG_OPTIONS:
        command.extend((option, str(config / filename)))

    print("\nApplying Thorium GRD/XTB rebase")
    run(command, thorium_root)
    merge = [sys.executable, str(merge_script), str(chromium_src), *profile_args]
    run(merge, thorium_root)
    run([*merge, "--check"], thorium_root)


def validate_inputs(
    thorium_root: Path,
    chromium_src: Path,
    base_plan: CopyPlan,
    windows_legacy: bool = False,
) -> None:
    require_checkout(chromium_src, "Chromium")
    require_file(chromium_src / "BUILD.gn", "Chromium root BUILD.gn")
    validate_copy_plan(base_plan, "Thorium setup source")

    for path in (
        thorium_root / "logos" / "thorium_ascii_art.txt",
        thorium_root / "infra" / "paths.py",
        thorium_root / "patch_scripts" / "series" / "apply_series.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "branding.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "grit_messages.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "resource_validation.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "update_config_from_patches.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "sync_grd_strings.py",
        thorium_root / "patch_scripts" / "grd_rebase" / "merge_thorium_xtb.py",
    ):
        require_file(path, "Thorium setup input")
    config = thorium_root / "patch_scripts" / "grd_rebase" / "config"
    require_file(config / "xtb_additions.tsv", "GRD rebase configuration")
    if windows_legacy:
        require_file(config / "windows_legacy_xtb_additions.tsv", "legacy XTB inventory")
    for _, filename in GRD_SYNC_CONFIG_OPTIONS:
        require_file(config / filename, "GRD rebase configuration")


def setup(thorium_root: Path, chromium_src: Path, profile: str, windows_legacy: bool = False) -> None:
    if profile not in ("default", "raspi", "sse2"):
        raise SetupError(f"unsupported setup profile: {profile}")
    if windows_legacy and profile == "raspi":
        raise SetupError("--windows-legacy cannot be combined with --raspi/--arm64")
    thorium_root = thorium_root.expanduser().resolve()
    chromium_src = chromium_src.expanduser().resolve()

    require_directory(thorium_root, "Thorium")
    output = chromium_src / "out" / "thorium"
    base_plan = base_copy_plan(thorium_root, chromium_src, profile, windows_legacy)
    raspi_plan = (
        raspi_copy_plan(thorium_root, chromium_src) if profile == "raspi" else CopyPlan()
    )
    validate_inputs(thorium_root, chromium_src, base_plan, windows_legacy)
    if profile == "raspi":
        validate_copy_plan(raspi_plan, "Raspberry Pi source")
        require_file(thorium_root / "logos/raspi_ascii_art.txt", "Raspberry Pi ASCII art")

    try:
        output.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise SetupError(f"failed to create {output}: {error}") from error

    destinations = copy_plan_destinations(base_plan)
    destinations.update(copy_plan_destinations(raspi_plan))
    current_files = {
        managed_relative_path(chromium_src, destination)
        for destination in destinations
    }
    manifest = output / SETUP_MANIFEST_NAME
    previous_files = read_setup_manifest(manifest)

    # Publish the ownership union before mutating either tree. If setup fails,
    # the next run can still clean every file this run may have copied.
    pending_files = previous_files | current_files
    if pending_files != previous_files:
        write_setup_manifest(manifest, pending_files)
    clean_stale_managed_files(chromium_src, previous_files, current_files)

    print("\nCopying Thorium source overlays over the Chromium tree")
    execute_copy_plan(base_plan)

    apply_patch_series(thorium_root, chromium_src, profile, windows_legacy)
    apply_grd_rebase(thorium_root, chromium_src, windows_legacy)

    if profile == "raspi":
        print("\nCopying Raspberry Pi ARM64 files")
        execute_copy_plan(raspi_plan)
        read_art(thorium_root / "logos/raspi_ascii_art.txt")

    read_art(thorium_root / "logos" / "thorium_ascii_art.txt")
    if pending_files != current_files:
        write_setup_manifest(manifest, current_files)
    print("\nDone!")
    print("\nEnjoy Thorium!\n")


def main(argv: Sequence[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        print("error: Python 3.11 or newer is required", file=sys.stderr)
        return 2
    if platform.system() not in ("Linux", "Darwin", "Windows"):
        print("error: only Linux, macOS, and Windows are supported", file=sys.stderr)
        return 2

    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        setup(args.thorium_root, args.chromium_src, args.profile, args.windows_legacy)
    except SetupError as error:
        print(f"{Path(sys.argv[0]).name}: {error}", file=sys.stderr)
        return EXIT_FAILURE
    except OSError as error:
        print(
            f"{Path(sys.argv[0]).name}: filesystem operation failed: {error}",
            file=sys.stderr,
        )
        return EXIT_FAILURE
    except KeyboardInterrupt:
        print(f"\n{Path(sys.argv[0]).name}: interrupted", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
