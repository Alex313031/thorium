#!/usr/bin/env python3

# Copyright (c) 2026 Alex313031 and gz83.

"""Package existing desktop Thorium developer tools and Content Shell builds."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import struct
import sys
import tempfile
import tomllib
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from infra.paths import THORIUM_ROOT_HELP, default_thorium_root, environment_path
from infra.portable.portable import (
    PortableError,
    output_lock,
    windows_executable_architecture,
    write_zip,
)

PROFILE_LABELS = {
    "none": "BASELINE",
    "sse2": "SSE2",
    "sse3": "SSE3",
    "sse4_1": "SSE4",
    "sse4_2": "SSE4.2",
    "avx": "AVX",
    "avx_fma": "AVX-FMA",
    "avx2": "AVX2-min",
    "avx2_fma": "AVX2",
    "avx512_skx": "AVX512",
}

# net:test_support contributes these source-tree fixtures through Shell's web
# test support. They are not application resources and were not shipped in the
# bundled Shell. All other runtime paths outside the build output are errors.
SOURCE_TEST_DATA = (
    "net/data/cert_net_fetcher_impl_unittest",
    "net/data/dns",
    "net/data/ov_name_constraints",
    "net/data/parse_certificate_unittest",
    "net/data/ssl",
    "net/data/url_request_unittest",
)


class PackageError(RuntimeError):
    """An expected error in the input build or package layout."""


def binary_architecture(path: Path) -> tuple[str, str] | None:
    """Inspect headers without executing target binaries (including cross builds)."""
    with path.open("rb") as stream:
        header = stream.read(20)
    if header.startswith(b"MZ"):
        return "win", windows_executable_architecture(path)
    if header.startswith(b"\x7fELF"):
        if len(header) < 20 or header[5] not in (1, 2):
            raise PackageError(f"invalid ELF header: {path}")
        machine = int.from_bytes(header[18:20], "little" if header[5] == 1 else "big")
        cpu = {(1, 3): "x86", (2, 62): "x64", (2, 183): "arm64"}.get((header[4], machine))
        if cpu is None:
            raise PackageError(f"unsupported ELF architecture: {path}")
        return "linux", cpu
    if header[:4] in (b"\xcf\xfa\xed\xfe", b"\xfe\xed\xfa\xcf"):
        endian = "<" if header[:4] == b"\xcf\xfa\xed\xfe" else ">"
        if len(header) < 20:
            raise PackageError(f"invalid Mach-O header: {path}")
        cpu = {0x1000007: "x64", 0x100000C: "arm64"}.get(struct.unpack(endian + "I", header[4:8])[0])
        if cpu is None:
            raise PackageError(f"unsupported Mach-O architecture: {path}")
        return "mac", cpu
    if header[:4] in (b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf",
                       b"\xbf\xba\xfe\xca", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xce"):
        raise PackageError(f"tools packages require single-architecture 64-bit Mach-O files: {path}")
    return None


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relative_path(value: str) -> Path:
    if not isinstance(value, str):
        raise PackageError("package paths must be strings")
    path = PurePosixPath(value)
    if not value or "\\" in value or ":" in value or path.is_absolute():
        raise PackageError(f"invalid relative package path: {value!r}")
    if ".." in path.parts or not path.parts:
        raise PackageError(f"path escapes the package directory: {value!r}")
    return Path(*path.parts)


def input_file(root: Path, name: str) -> Path:
    path = root / relative_path(name)
    if path.is_symlink() or not path.is_file():
        raise PackageError(f"required input is missing or not a regular file: {path}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise PackageError(f"input escapes its directory: {path}")
    return path


def read_metadata(out: Path, expected_version: str | None) -> dict:
    path = input_file(out, "thorium_tools_metadata.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise PackageError("unsupported tools metadata; regenerate the patched GN build")
    supported = {"win": ("x86", "x64", "arm64"), "linux": ("x86", "x64", "arm64"),
                 "mac": ("x64", "arm64")}
    if (not isinstance(data.get("os"), str)
            or data.get("cpu") not in supported.get(data.get("os"), ())):
        raise PackageError("unsupported desktop OS/CPU in GN tools metadata")
    if data["os"] != "win" and os.name == "nt":
        raise PackageError("package Linux/macOS builds on Linux/WSL or macOS to preserve Unix modes and links")
    if data.get("component") is not False or data.get("debug") is not False:
        raise PackageError("tools ZIPs currently require a non-component Release build")
    version = data.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version):
        raise PackageError("invalid browser version in GN tools metadata")
    if expected_version and version != expected_version:
        raise PackageError(f"expected version {expected_version}, found {version}")
    if not isinstance(data.get("profile"), str) or data["profile"] not in PROFILE_LABELS:
        raise PackageError("unsupported thorium_x86_profile in GN tools metadata")
    if data["cpu"] == "arm64" and data["profile"] != "none":
        raise PackageError("ARM64 metadata must not select an x86 SIMD profile")
    source = data.get("source_root")
    if (not isinstance(source, str) or not source or "\\" in source or ":" in source
            or PurePosixPath(source).is_absolute()):
        raise PackageError("invalid source root in GN tools metadata")
    source_root = (out / source).resolve()
    if source_root == out or not out.is_relative_to(source_root):
        raise PackageError("GN source root must contain the build output directory")
    required = data.get("shell_required")
    minimum = {"win": {"thorium_shell.exe", "content_shell.pak"},
               "linux": {"thorium_shell", "chrome_sandbox", "content_shell.pak"},
               "mac": {"Thorium Shell.app/Contents/MacOS/Thorium Shell",
                       "Thorium Shell.app/Contents/Info.plist"}}
    if (not isinstance(required, list) or not all(isinstance(p, str) for p in required)
            or not minimum[data["os"]].issubset(required)):
        raise PackageError("invalid Shell runtime requirements in GN tools metadata")
    for name in required:
        relative_path(name)
    if data["os"] == "mac" and data.get("shell_bundle") != "Thorium Shell.app":
        raise PackageError("expected the default Thorium Shell.app bundle")
    if not isinstance(data.get("external_clearkey", True), bool):
        raise PackageError("invalid external ClearKey selection in GN tools metadata")
    if data["os"] != "win":
        policy_root = relative_path(data["policy_root"])
        files = data.get("policy_files")
        if not isinstance(files, list) or not files:
            raise PackageError("GN metadata omits policy template outputs")
        for name in files:
            if not isinstance(name, str) or not relative_path(name).is_relative_to(policy_root):
                raise PackageError("policy output is outside the declared template directory")
        policy_paths = {relative_path(name) for name in files}
        documents = [
            path for path in policy_paths if path.name == "chrome_policy_list.html"
        ]
        if not documents or any(
            path.with_name("chrome_policy_atomic_groups_list.html") not in policy_paths
            for path in documents
        ):
            raise PackageError(
                "policy metadata omits atomic-group documentation; "
                "regenerate the patched GN build"
            )
    return data


class Payload:
    def __init__(self, staging: Path, cpu: str, target_os: str):
        self.staging = staging
        self.cpu = cpu
        self.target_os = target_os
        self.files: dict[str, dict] = {}
        self.manifests: dict[str, str] = {}
        self.excluded_test_data: list[dict] = []
        staging.mkdir()

    def add(self, source: Path, destination: str, *, cpu: str | None = None,
            executable: bool = False) -> None:
        relative = relative_path(destination)
        if source.is_symlink() or not source.is_file():
            raise PackageError(f"required input is not a regular file: {source}")
        key = relative.as_posix().casefold()
        digest = sha256(source)
        existing = self.files.get(key)
        if existing:
            if existing.get("sha256") != digest or existing["path"] != relative.as_posix():
                raise PackageError(f"conflicting package inputs: {destination}")
            return
        record = {"path": relative.as_posix(), "size": source.stat().st_size,
                  "sha256": digest}
        binary = binary_architecture(source)
        if binary is not None:
            target_os, architecture = binary
            if (target_os, architecture) != (self.target_os, cpu or self.cpu):
                raise PackageError(
                    f"wrong binary platform for {source.name}: expected {self.target_os}/{cpu or self.cpu}, "
                    f"found {target_os}/{architecture}"
                )
            record["architecture"] = architecture
        elif self.target_os == "win" and source.suffix.lower() in (".exe", ".dll"):
            raise PackageError(f"invalid Windows binary: {source}")
        if self.target_os != "win":
            # Preserve executable bits, never transfer setuid/setgid permissions.
            record["mode"] = 0o755 if executable else stat.S_IMODE(source.stat().st_mode) & 0o777
        target = self.staging / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if "mode" in record:
            target.chmod(record["mode"])
        if sha256(target) != digest:
            raise PackageError(f"input changed while it was being copied: {source}")
        self.files[key] = record

    def add_link(self, source: Path, destination: str, boundary: Path) -> None:
        target = os.readlink(source)
        resolved = source.resolve(strict=True)
        if (Path(target).is_absolute() or not resolved.is_relative_to(boundary)
                or self.target_os == "win"):
            raise PackageError(f"unsupported runtime link: {source} -> {target}")
        relative = relative_path(destination)
        key = relative.as_posix().casefold()
        record = {"path": relative.as_posix(), "symlink": target}
        if key in self.files:
            if self.files[key] != record:
                raise PackageError(f"conflicting package link: {destination}")
            return
        output = self.staging / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        output.symlink_to(target, target_is_directory=source.is_dir())
        self.files[key] = record

    def tree(self, source: Path, out: Path, destination: str) -> set[str]:
        """Keep relative links and bundle layout; never follow directory links."""
        included = set()
        paths = [source]
        is_directory = source.is_dir() and not source.is_symlink()
        if is_directory:
            paths += sorted(source.rglob("*"))
        boundary = source if is_directory else out
        for path in paths:
            relative = path.relative_to(out).as_posix()
            if (any(part.endswith(".dSYM") for part in path.parts)
                    or path.suffix.lower() in (".pdb", ".debug")):
                continue
            target = f"{destination}/{relative}" if destination else relative
            if path.is_symlink():
                self.add_link(path, target, boundary)
            elif path.is_dir():
                (self.staging / relative_path(target)).mkdir(parents=True, exist_ok=True)
                continue
            elif path.is_file():
                self.add(path, target)
            else:
                raise PackageError(f"unsupported special runtime file: {path}")
            included.add(relative.casefold())
        return included

    def runtime(self, out: Path, product: str, destination: str,
                source_root: Path) -> set[str]:
        manifest = input_file(out, f"thorium_{product}.runtime_deps")
        self.manifests[manifest.name] = sha256(manifest)
        included: set[str] = set()
        names = [
            line.strip() for line in manifest.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        linux_driver = self.target_os == "linux" and product == "driver"
        if linux_driver and not any(
            PurePosixPath(name).as_posix() == "chromedriver.unstripped" for name in names
        ):
            raise PackageError(
                "Linux Driver manifest omits the executable dependency closure; "
                "regenerate the patched GN build"
            )
        for name in names:
            relative = PurePosixPath(name)
            if "\\" in name or ":" in name or relative.is_absolute() or not relative.parts:
                raise PackageError(f"invalid GN runtime path: {name}")
            if linux_driver and relative.as_posix() in (
                "chromedriver.unstripped", "chromedriver.debug"
            ):
                # The unstripped executable makes GN traverse its runtime deps.
                # Only the stripped chromedriver is distributed, without symbols.
                continue
            source = out / Path(*relative.parts)
            resolved = source.resolve()
            if not resolved.is_relative_to(out):
                if resolved.is_relative_to(source_root):
                    source_name = resolved.relative_to(source_root).as_posix()
                    if any(source_name == item or source_name.startswith(item + "/")
                           for item in SOURCE_TEST_DATA):
                        self.excluded_test_data.append({"product": product, "path": source_name})
                        continue
                raise PackageError(f"unrecognized runtime input outside the build output: {name}")
            if source == out or resolved == out:
                raise PackageError("runtime manifest must not collect the entire output directory")
            if not source.exists():
                raise PackageError(f"runtime input is missing: {source}")
            included.update(self.tree(source, out, destination))
        return included

    def require_binary(self, name: str, *, executable: bool = False) -> None:
        record = self.files.get(name.casefold(), {})
        if record.get("architecture") != self.cpu:
            raise PackageError(f"required native binary is missing or invalid: {name}")
        if executable and self.target_os != "win" and not record.get("mode", 0) & 0o111:
            raise PackageError(f"required binary is not executable: {name}")

    def require(self, included: set[str], names: Sequence[str], product: str) -> None:
        missing = [name for name in names if name.casefold() not in included]
        if missing:
            raise PackageError(f"{product} payload omits required files: {missing}")

    def finish(self, metadata: dict) -> None:
        if any(name in self.files for name in ("package.json", "sha256sums")):
            raise PackageError("runtime inputs collide with package metadata")
        record = dict(metadata)
        record["runtime_manifests"] = self.manifests
        record["excluded_source_test_data"] = self.excluded_test_data
        record["files"] = sorted(self.files.values(), key=lambda entry: entry["path"])
        # Every link must still resolve inside the assembled archive, including
        # links whose targets were separately listed in a GN manifest.
        for name, entry in self.files.items():
            if "symlink" in entry:
                path = self.staging / relative_path(entry["path"])
                if not path.resolve(strict=True).is_relative_to(self.staging):
                    raise PackageError(f"link escapes the assembled package: {name}")
        (self.staging / "package.json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        checksums = [
            f"{sha256(path)}  {path.relative_to(self.staging).as_posix()}\n"
            for path in sorted(self.staging.rglob("*")) if path.is_file() and not path.is_symlink()
        ]
        (self.staging / "SHA256SUMS").write_text("".join(checksums), encoding="utf-8")


def add_pak(payload: Payload, root: Path) -> dict:
    selections = {("win", "x86"): [("pak-win/pak_mingw32.exe", "pak_mingw32.exe", "x86"),
                                    ("pak-win/pak_mingw64.exe", "pak_mingw64.exe", "x64")],
                  ("linux", "x64"): [("pak", "pak", "x64")],
                  ("linux", "arm64"): [("pak_arm64", "pak", "arm64")]}
    selections["win", "x64"] = selections["win", "x86"]
    selected = selections.get((payload.target_os, payload.cpu))
    if selected is None:
        return {"included": False, "reason": f"No native {payload.target_os}/{payload.cpu} PAK prebuilt is supplied."}
    pak = root / "pak_src"
    binaries = pak / "binaries"
    manifest = input_file(binaries, "SHA256SUMS")
    entries = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fields = line.split(None, 1)
        if len(fields) != 2 or not re.fullmatch(r"[0-9a-f]{64}", fields[0]):
            raise PackageError("invalid PAK checksum manifest")
        digest, name = fields
        if name in entries:
            raise PackageError(f"duplicate PAK checksum entry: {name}")
        entries[name] = digest
    for name, filename, cpu in selected:
        source = input_file(binaries, name)
        if entries.get(name) != sha256(source):
            raise PackageError(f"PAK prebuilt does not match SHA256SUMS: {name}")
        payload.add(source, f"pak/{filename}", cpu=cpu, executable=True)
    if payload.target_os == "win":
        for filename in ("pack.bat", "unpack.bat"):
            payload.add(input_file(binaries, f"pak-win/{filename}"), f"pak/{filename}")
    payload.add(input_file(pak, "LICENSE"), "pak/LICENSE")
    payload.add(input_file(root, "infra/tools/README.pak.txt"), "pak/README.txt")
    with input_file(pak, "Cargo.toml").open("rb") as stream:
        version = tomllib.load(stream)["package"]["version"]
    return {"included": True, "source_version": version,
            "architectures": [cpu for _, _, cpu in selected], "checksum_manifest": sha256(manifest)}


def prepare(kind: str, out: Path, root: Path, staging: Path,
            build: dict, legacy: bool) -> Payload:
    target_os = build["os"]
    payload = Payload(staging, build["cpu"], target_os)
    metadata = {"schema_version": 1, "kind": kind, "build": build,
                "legacy_label": legacy}
    payload.add(input_file(out, "LICENSE.thorium_tools"), "LICENSE")
    source_root = (out / build["source_root"]).resolve()
    if kind == "shell":
        if target_os == "mac":
            bundle = out / build["shell_bundle"]
            if bundle.is_symlink() or not bundle.is_dir():
                raise PackageError(f"missing Shell app bundle: {bundle}")
            included = payload.tree(bundle, out, "")
            executable = "Thorium Shell.app/Contents/MacOS/Thorium Shell"
            payload.require_binary(executable, executable=True)
            for name in build["shell_required"]:
                if "/MacOS/" in name or name.endswith("/chrome_crashpad_handler"):
                    payload.require_binary(name, executable=True)
                elif name.endswith((".dylib", "/Thorium Shell Framework")):
                    payload.require_binary(name)
        else:
            included = payload.runtime(out, "shell", "BIN", source_root)
            executable = "thorium_shell.exe" if target_os == "win" else "thorium_shell"
            payload.require_binary(f"BIN/{executable}", executable=True)
            if target_os == "linux":
                payload.require_binary("BIN/chrome_sandbox", executable=True)
        payload.require(included, build["shell_required"], "Shell")
        payload.add(input_file(out, "THIRD_PARTY_NOTICES.thorium_shell"),
                    "THIRD_PARTY_NOTICES")
        if target_os == "win":
            payload.add(input_file(root, "infra/tools/launchers/windows-shell.cmd"),
                        "THORIUM_SHELL.BAT")
            launcher = staging / "THORIUM_SHELL.BAT"
            contents = launcher.read_bytes().replace(b"\r\n", b"\n")
            launcher.write_bytes(contents.replace(b"\n", b"\r\n"))
            payload.files["thorium_shell.bat"]["sha256"] = sha256(launcher)
            payload.files["thorium_shell.bat"]["size"] = launcher.stat().st_size
        else:
            filename = "linux-shell.sh" if target_os == "linux" else "macos-shell.command"
            destination = "THORIUM-SHELL" if target_os == "linux" else "THORIUM-SHELL.command"
            payload.add(input_file(root, f"infra/tools/launchers/{filename}"),
                        destination, executable=True)
        (staging / "USER_DATA").mkdir()
    else:
        included = payload.runtime(out, "driver", "driver", source_root)
        driver = "chromedriver.exe" if target_os == "win" else "chromedriver"
        payload.require(included, [driver], "ChromeDriver")
        payload.require_binary(f"driver/{driver}", executable=True)
        for name in ("LICENSE.chromedriver", "THIRD_PARTY_NOTICES.chromedriver"):
            payload.add(input_file(out, name), f"driver/{name}")
        if build.get("external_clearkey", True):
            included = payload.runtime(out, "clearkey", "clearkey", source_root)
            filename = {"win": "clearkeycdm.dll", "linux": "libclearkeycdm.so",
                        "mac": "libclearkeycdm.so"}[target_os]
            cdm = f"ClearKeyCdm/_platform_specific/{target_os}_{build['cpu']}/{filename}"
            payload.require(included, [cdm], "External ClearKey")
            payload.require_binary(f"clearkey/{cdm}")
            payload.add(input_file(out, "THIRD_PARTY_NOTICES.thorium_clearkey"),
                        "clearkey/THIRD_PARTY_NOTICES")
        if target_os == "win":
            payload.add(input_file(out, "policy_templates.zip"), "policies/policy_templates.zip")
        else:
            policy_root = relative_path(build["policy_root"])
            for name in build["policy_files"]:
                relative = relative_path(name).relative_to(policy_root)
                payload.add(input_file(out, name), f"policies/{relative.as_posix()}")
        metadata["pak"] = add_pak(payload, root)
    payload.add(input_file(root, f"infra/tools/README.{kind}.txt"), "README.txt")
    payload.finish(metadata)
    return payload


def archive_name(kind: str, build: dict, legacy: bool) -> str:
    if legacy and build["os"] != "win":
        raise PackageError("--legacy only labels Windows REWORK builds")
    if build["cpu"] == "arm64":
        if legacy:
            raise PackageError("Windows Legacy packages do not support ARM64")
        variant = "ARM64"
    else:
        variant = PROFILE_LABELS[build["profile"]]
        if build["cpu"] == "x86" and build["os"] == "win":
            variant = "WIN32_" + variant
    if build["os"] != "win":
        platform = "Linux" if build["os"] == "linux" else "MacOS"
        variant = f"{platform}_{build['cpu']}_{variant}"
    if legacy:
        variant = "LEGACY_" + variant
    return f"Thorium_{kind.title()}_{variant}_{build['version']}.zip"


def publish(payload: Payload, output: Path, *, force: bool) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    checksum = output.with_name(output.name + ".sha256")
    with output_lock(output):
        if not force and (output.exists() or checksum.exists()):
            raise PackageError(f"output already exists; pass --force to replace it: {output}")
        with tempfile.TemporaryDirectory(prefix=".thorium-tools-", dir=output.parent) as temporary:
            temporary = Path(temporary)
            archive = temporary / "archive.zip"
            write_zip(payload.staging, archive, force=False)
            digest = temporary / "archive.sha256"
            digest.write_text(f"{sha256(archive)}  {output.name}\n", encoding="utf-8")
            os.replace(archive, output)
            os.replace(digest, checksum)


def parse_arguments(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=environment_path,
                        help="existing GN output directory built with thorium_tools")
    parser.add_argument("--output-dir", type=environment_path,
                        help="ZIP destination (default: OUT_DIR/packages)")
    parser.add_argument("--kind", choices=("all", "tools", "shell"), default="all")
    parser.add_argument("--thorium-root", type=environment_path, default=default_thorium_root(),
                        help=THORIUM_ROOT_HELP)
    parser.add_argument("--expected-version", help="require this browser version in GN metadata")
    parser.add_argument("--legacy", action="store_true",
                        help="label packages from a Windows Legacy/REWORK build")
    parser.add_argument("--force", action="store_true", help="replace existing ZIPs and checksums")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_arguments(sys.argv[1:] if argv is None else argv)
    try:
        out = args.out_dir.resolve()
        root = args.thorium_root.resolve()
        output_dir = (args.output_dir or out / "packages").resolve()
        build = read_metadata(out, args.expected_version)
        kinds = ("tools", "shell") if args.kind == "all" else (args.kind,)
        outputs = [output_dir / archive_name(kind, build, args.legacy) for kind in kinds]
        for output in outputs:
            checksum = output.with_name(output.name + ".sha256")
            if not args.force and (output.exists() or checksum.exists()):
                raise PackageError(f"output already exists: {output}; pass --force to replace it")
        with tempfile.TemporaryDirectory(prefix="thorium-tools-stage-") as temporary:
            staging = Path(temporary)
            payloads = [
                prepare(kind, out, root, staging / kind, build, args.legacy)
                for kind in kinds
            ]
            for payload, output in zip(payloads, outputs):
                publish(payload, output, force=args.force)
                print(f"Created: {output}")
        return 0
    except (PackageError, PortableError, OSError, ValueError, KeyError, shutil.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("error: packaging interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
