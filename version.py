#!/usr/bin/env python3

# Copyright (c) 2026 Alex313031 and gz83.

"""Check out and prepare Chromium for the current Thorium version."""

import argparse
import os
import platform
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from typing import Sequence

from chromium_sync import (
    CheckoutError,
    checkout_revision,
    download_checkout,
    fetch_revision,
    is_shallow_checkout,
    local_revision_ref,
    prepare_dependencies,
    prepare_git_checkout,
    require_checkout,
    resolve_target_os,
    sync_dependencies,
)

# Master Thorium version, bump here for Chromium upgrades
THORIUM_VERSION = "159.0.8154.74"

EXIT_FAILURE = 111

class VersionError(RuntimeError):
    """An expected Chromium checkout or synchronization failure."""


def environment_path(value: str) -> Path:
    return Path(os.path.expandvars(value)).expanduser()


def default_chromium_src() -> Path:
    configured = os.environ.get("CR_DIR")
    if configured:
        return environment_path(configured)
    if os.name == "nt":
        return Path("C:/src/chromium/src")
    return Path.home() / "chromium" / "src"


def default_thorium_root() -> Path:
    configured = os.environ.get("THOR_DIR")
    if configured:
        return environment_path(configured)
    # This script lives in the Thorium checkout, so its own directory locates
    # the gclient template even when the repository is not at ~/thorium.
    return Path(__file__).resolve().parent


def default_depot_tools() -> Path:
    configured = os.environ.get("DEPOT_TOOLS_DIR")
    if configured:
        return environment_path(configured)
    gclient = shutil.which("gclient")
    if gclient:
        return Path(gclient).resolve().parent
    if os.name == "nt":
        return Path("C:/src/depot_tools")
    return Path.home() / "depot_tools"


def sysroot_architectures() -> tuple[str, ...]:
    return ("amd64", "arm64") if sys.platform.startswith("linux") else ()


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Check out the Chromium tag used by the current Thorium version, "
            "downloading the checkout first if asked."
        ),
        epilog=(
            "A checkout without full Git history is detected automatically: "
            "only the pinned tag is fetched and gclient syncs with "
            "--no-history."
        ),
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help=(
            f"create a new Chromium checkout containing only {THORIUM_VERSION}; "
            "aborts if the target directory is not empty"
        ),
    )
    parser.add_argument(
        "--target-os",
        action="append",
        metavar="OS",
        help=(
            "target_os entry for the .gclient written by --download; "
            "repeatable and comma-separated (default: the host OS)"
        ),
    )
    parser.add_argument(
        "--full-history",
        action="store_true",
        help="with --download, clone the complete Chromium history",
    )
    parser.add_argument(
        "--chromium-src",
        type=environment_path,
        default=default_chromium_src(),
        metavar="PATH",
        help="Chromium src directory (default: CR_DIR or the platform default)",
    )
    parser.add_argument(
        "--thorium-root",
        type=environment_path,
        default=default_thorium_root(),
        metavar="PATH",
        help=(
            "Thorium repository root for the gclient template and Widevine "
            "overlays (default: THOR_DIR or this script's directory)"
        ),
    )
    parser.add_argument(
        "--depot-tools",
        type=environment_path,
        default=default_depot_tools(),
        metavar="PATH",
        help=(
            "depot_tools directory (default: DEPOT_TOOLS_DIR, the gclient "
            "location, or the platform default)"
        ),
    )
    return parser.parse_args(argv)


def find_command(name: str) -> str:
    executable = shutil.which(name)
    if executable is None:
        raise VersionError(
            f"required command '{name}' was not found in PATH; "
            "ensure depot_tools and Git are installed"
        )
    return executable


def depot_command(depot_tools: Path, name: str) -> str:
    suffix = ".bat" if os.name == "nt" else ""
    command = depot_tools / f"{name}{suffix}"
    if not command.is_file():
        raise VersionError(f"depot_tools command does not exist: {command}")
    return str(command)


def run(command: Sequence[str], cwd: Path) -> None:
    printable = (
        subprocess.list2cmdline(command) if os.name == "nt" else shlex.join(command)
    )
    print(f"\n[{cwd}] {printable}", flush=True)
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except OSError as error:
        raise VersionError(f"could not run {printable}: {error}") from error
    except subprocess.CalledProcessError as error:
        raise VersionError(
            f"command failed with exit code {error.returncode}: {printable}"
        ) from error


def require_file(path: Path, description: str) -> None:
    if not path.is_file():
        raise VersionError(f"{description} does not exist: {path}")


def prepare_environment(depot_tools: Path) -> None:
    os.environ["DEPOT_TOOLS_DIR"] = str(depot_tools)
    os.environ["PATH"] = str(depot_tools) + os.pathsep + os.environ.get("PATH", "")


def install_sysroots(chromium_src: Path) -> None:
    sysroot_arches = sysroot_architectures()
    if not sysroot_arches:
        print("\nSkipping Linux sysroots on non-Linux host")
        return
    print("\nInstalling Linux sysroots for AMD64 and ARM64", flush=True)
    sysroot_installer = (
        chromium_src / "build" / "linux" / "sysroot_scripts" / "install-sysroot.py"
    )
    require_file(sysroot_installer, "Linux sysroot installer")
    for architecture in sysroot_arches:
        run(
            [sys.executable, str(sysroot_installer), f"--arch={architecture}"],
            chromium_src,
        )


def download(
    chromium_src: Path,
    thorium_root: Path,
    depot_tools: Path,
    target_os: Sequence[str],
    *,
    shallow: bool,
) -> None:
    chromium_src = chromium_src.expanduser().resolve()
    thorium_root = thorium_root.expanduser().resolve()
    depot_tools = depot_tools.expanduser().resolve()

    prepare_environment(depot_tools)
    git = find_command("git")
    gclient = depot_command(depot_tools, "gclient")

    download_checkout(
        git,
        gclient,
        chromium_src,
        thorium_root,
        THORIUM_VERSION,
        target_os,
        shallow=shallow,
        run=run,
        banner=f"Current Thorium version is: {THORIUM_VERSION}",
    )
    install_sysroots(chromium_src)

    print("\nDone! You can now run 'setup.py'.")


def prepare_checkout(
    chromium_src: Path,
    depot_tools: Path,
    *,
    thorium_root: Path | None = None,
) -> None:
    chromium_src = chromium_src.expanduser().resolve()
    depot_tools = depot_tools.expanduser().resolve()

    prepare_environment(depot_tools)

    require_checkout(chromium_src, "Chromium")
    git = find_command("git")
    gclient = depot_command(depot_tools, "gclient")

    shallow = is_shallow_checkout(git, chromium_src)

    print(f"\nCurrent Thorium version is: {THORIUM_VERSION}\n")
    print(f"Checking out tags/{THORIUM_VERSION} in {chromium_src}")
    if shallow:
        print("Checkout has no Git history; fetching only that revision.")

    prepare_git_checkout(git, chromium_src)

    # A single-revision checkout only holds the tags it was asked for, so the
    # pinned tag has to be fetched before it can be checked out.
    checkout_ref = local_revision_ref(git, chromium_src, THORIUM_VERSION)
    if checkout_ref is None:
        checkout_ref = fetch_revision(
            git, chromium_src, THORIUM_VERSION, shallow=shallow, run=run
        )
    checkout_revision(git, chromium_src, checkout_ref, run)
    run([git, "clean", "-ffd"], chromium_src)

    prepare_dependencies(
        gclient,
        git,
        chromium_src,
        run,
        thorium_root=thorium_root or default_thorium_root(),
    )
    sync_dependencies(git, gclient, chromium_src, shallow=shallow, run=run)
    install_sysroots(chromium_src)

    print(f"\nChromium tree is checked out at tag: {THORIUM_VERSION}")
    print("\nDone! You can now run 'setup.py'.")


def main(argv: Sequence[str] | None = None) -> int:
    if sys.version_info < (3, 11):
        print("error: Python 3.11 or newer is required", file=sys.stderr)
        return 2
    if platform.system() not in ("Linux", "Darwin", "Windows"):
        print("error: only Linux, macOS, and Windows are supported", file=sys.stderr)
        return 2

    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        download_only = (
            ("--target-os", args.target_os),
            ("--full-history", args.full_history),
        )
        if not args.download:
            for name, value in download_only:
                if value:
                    raise VersionError(f"{name} requires --download")
        if args.download:
            download(
                args.chromium_src,
                args.thorium_root,
                args.depot_tools,
                resolve_target_os(args.target_os),
                shallow=not args.full_history,
            )
        else:
            prepare_checkout(
                args.chromium_src, args.depot_tools, thorium_root=args.thorium_root
            )
    except (VersionError, CheckoutError) as error:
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
