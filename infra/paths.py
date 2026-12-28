#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.

"""Shared checkout paths for Thorium's build and maintenance tools."""

import os
from pathlib import Path
import shutil


CHROMIUM_SRC_HELP = (
    "Chromium src directory (default: CR_DIR, CR_SRC_DIR, CHROMIUM_SRC, "
    "CHROMIUM_SRC_DIR, or the platform default)"
)
THORIUM_ROOT_HELP = "Thorium repository root (default: THOR_DIR or this repository)"
DEPOT_TOOLS_HELP = (
    "depot_tools directory (default: DEPOT_TOOLS_DIR, the gclient location, "
    "or the platform default)"
)


def environment_path(value: str) -> Path:
    return Path(os.path.expandvars(value)).expanduser()


def default_chromium_src() -> Path:
    for name in ("CR_DIR", "CR_SRC_DIR", "CHROMIUM_SRC", "CHROMIUM_SRC_DIR"):
        value = os.environ.get(name)
        if value:
            return environment_path(value)
    if os.name == "nt":
        return Path("C:/src/chromium/src")
    return Path.home() / "chromium" / "src"


def default_thorium_root() -> Path:
    configured = os.environ.get("THOR_DIR")
    if configured:
        return environment_path(configured)
    return Path(__file__).resolve().parents[1]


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
