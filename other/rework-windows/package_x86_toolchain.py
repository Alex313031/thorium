#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.
"""Make a depot_tools archive with legacy Windows desktop release runtimes on Linux."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


def library_paths(base, splat, architectures):
    with ZipFile(base) as archive:
        files = {name.casefold(): name for name in archive.namelist()}
    # Keep the host tools, SDK headers and import libraries from the base archive.
    # These are the static release runtime libraries used by /MT builds.
    libraries = [
        (r"vc/tools/msvc/[^/]+/lib", splat / "crt/lib",
         ("libcmt.lib", "libvcruntime.lib", "libcpmt.lib", "libcpmt1.lib",
          "libconcrt.lib", "libconcrt1.lib", "oldnames.lib", "delayimp.lib")),
        (r"windows kits/10/lib/[^/]+/ucrt", splat / "sdk/lib/ucrt",
         ("libucrt.lib",)),
    ]
    replacements = {}
    for arch in architectures:
        xwin_arch = {"x86": "x86", "x64": "x86_64"}[arch]
        for pattern, source, names in libraries:
            anchor = f"{pattern}/{arch}/{re.escape(names[0])}"
            matches = [path for path in files if re.fullmatch(anchor, path)]
            if len(matches) != 1:
                raise ValueError(f"Expected one {arch} {names[0]} in the base toolchain, found {matches}")
            prefix = files[matches[0]].rsplit("/", 1)[0]
            for name in names:
                lib = source / xwin_arch / name
                if not lib.is_file():
                    raise ValueError(f"Missing {arch} release library: {lib}")
                dest = f"{prefix}/{name}"
                replacements[files.get(dest.casefold(), dest)] = lib
    return replacements


def tree_hash(path):
    # Match depot_tools CalculateHash('vs_files', None), including its path prefix.
    digest = hashlib.sha1()
    with ZipFile(path) as archive:
        files = [entry for entry in archive.infolist() if not entry.is_dir()]
        for entry in sorted(files, key=lambda f: f.filename.replace("/", "\\").lower()):
            name = entry.filename.replace("/", "\\").lower()
            digest.update(("vs_files\\" + name).encode("utf-8"))
            with archive.open(entry) as stream:
                while chunk := stream.read(1024 * 1024):
                    digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path, help="M159 depot_tools ZIP")
    parser.add_argument("--xwin-splat", required=True, type=Path,
                        help="xwin output containing the v142 and SDK 22621 libraries")
    parser.add_argument("--arch", choices=("x86", "x64", "both"), default="x86",
                        help="runtime libraries to replace (default: x86)")
    parser.add_argument("--output-dir", required=True, type=Path, help="local archive store")
    args = parser.parse_args()
    base = args.base.resolve(strict=True)
    architectures = ("x86", "x64") if args.arch == "both" else (args.arch,)
    replacements = library_paths(base, args.xwin_splat, architectures)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output_dir) as temp:
        packed = Path(temp).resolve() / "rework.zip"
        # Info-ZIP copies unchanged entries in their original compressed form.
        subprocess.run(["zip", "-q", "-U", str(base), "--out", str(packed),
                        "-x", *replacements], check=True)
        with ZipFile(packed, "a", compression=ZIP_DEFLATED, compresslevel=1) as archive:
            for dest, lib in replacements.items():
                archive.write(lib, dest)
        sha = tree_hash(packed)
        dest = args.output_dir / (sha[:10] + ".zip")
        try:
            os.link(packed, dest)
        except FileExistsError:
            if tree_hash(dest) != sha:
                raise ValueError(f"A different toolchain already exists at {dest}")
        print(dest.resolve())


if __name__ == "__main__":
    main()
