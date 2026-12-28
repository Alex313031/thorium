# Copyright (c) 2026 Alex313031 and gz83.

"""Shared GN and Ninja helpers for Thorium build entry points."""

import argparse
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
from typing import Sequence


NINJA_STATUS = "[%r processes, %f/%t @ %o/s | %e sec. ] "


class BuildError(RuntimeError):
    """An expected build configuration, command or packaging failure."""


class BuildFailure(BuildError):
    """A failed autoninja phase whose exit status must be preserved."""

    def __init__(self, phase: int, phase_count: int, returncode: int) -> None:
        super().__init__(
            f"build phase {phase}/{phase_count} failed with exit code {returncode}"
        )
        self.returncode = returncode


def positive_integer(value: str) -> int:
    try:
        number = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be an integer") from error
    if number < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def normalize_exit_status(returncode: int) -> int:
    if returncode < 0:
        return 128 + abs(returncode)
    return returncode


def resolve_out_dir(chromium_src: Path, out_dir: Path) -> Path:
    if not out_dir.is_absolute():
        out_dir = chromium_src / out_dir
    return out_dir.resolve()


def find_tool(name: str) -> Path:
    executable = shutil.which(name)
    if not executable:
        raise BuildError(
            f"{name} was not found in PATH; add depot_tools to PATH first"
        )
    return Path(executable).resolve()


def platform_command(executable: Path, arguments: Sequence[str]) -> list[str]:
    if os.name == "nt" and executable.suffix.lower() in {".bat", ".cmd"}:
        python_wrapper = executable.with_suffix(".py")
        if not python_wrapper.is_file():
            raise BuildError(
                "refusing to invoke batch wrapper without a Python companion: "
                f"{executable}"
            )
        return [sys.executable, str(python_wrapper), *arguments]
    return [str(executable), *arguments]


def display_command(command: Sequence[str]) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline(command)
    return shlex.join(command)


def read_gn_argument(
    gn: Path, chromium_src: Path, out_dir: Path, name: str
) -> str:
    command = platform_command(
        gn,
        ["args", str(out_dir), f"--list={name}", "--short"],
    )
    try:
        result = subprocess.run(
            command,
            check=True,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            cwd=chromium_src,
        )
    except subprocess.CalledProcessError as error:
        details = (error.stderr or error.stdout or "").strip()
        suffix = f": {details}" if details else ""
        raise BuildError(f"could not read GN argument {name}{suffix}") from error
    except OSError as error:
        raise BuildError(f"could not run GN: {error}") from error

    prefix = f"{name} = "
    for line in result.stdout.splitlines():
        value = line.strip()
        if value.startswith(prefix):
            value = value[len(prefix) :].strip()
            if len(value) >= 2 and value[0] == value[-1] == '"':
                return value[1:-1]
            return value
    raise BuildError(f"GN did not report a value for {name}")


def build_environment() -> dict[str, str]:
    environment = os.environ.copy()
    # Chromium uses its bundled Go toolchain. Leave the caller's environment intact.
    environment.pop("GOPATH", None)
    environment.pop("GOROOT", None)
    environment["NINJA_SUMMARIZE_BUILD"] = "1"
    environment.setdefault("NINJA_STATUS", NINJA_STATUS)
    return environment
