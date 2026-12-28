#!/usr/bin/env python3
# Based on RobRich999's LLVM_Optimized_AVX2/build.py, supplied for Thorium.
# Thorium integration: standalone checkout selection and dry-run support.

"""Build RobRich999's optimized LLVM toolchain from an x86-64 Linux host."""

import argparse
from contextlib import contextmanager
import datetime
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from infra.paths import (
    CHROMIUM_SRC_HELP,
    default_chromium_src,
    environment_path,
)
from infra.build_tools import normalize_exit_status

# Keep the runtime layout version used by the supplied build script.
CLANG_VERSION = "24"


def configure_paths(chromium_src):
    """Locate build inputs and outputs without replacing Chromium's scripts."""
    global CHROMIUM_DIR, LLVM_DIR, OUTPUT_DIR, CHROMIUM_UPDATE_SCRIPT
    global DEPS_SRC_DIR, DEPS_INSTALL_DIR

    CHROMIUM_DIR = os.path.abspath(os.path.expanduser(os.path.expandvars(chromium_src)))
    LLVM_DIR = os.path.join(CHROMIUM_DIR, 'third_party', 'llvm')
    OUTPUT_DIR = os.path.join(CHROMIUM_DIR, 'third_party', 'llvm-build', 'Release+Asserts')
    CHROMIUM_UPDATE_SCRIPT = os.path.join(CHROMIUM_DIR, 'tools', 'clang', 'scripts', 'update.py')
    DEPS_SRC_DIR = os.path.join(CHROMIUM_DIR, 'third_party', 'llvm-deps-src')
    DEPS_INSTALL_DIR = os.path.join(CHROMIUM_DIR, 'third_party', 'llvm-deps-install')


configure_paths(default_chromium_src())

LLVM_GIT_URL = "https://github.com/llvm/llvm-project.git"

# Dependency Source URLs
ZLIB_URL = "https://github.com/madler/zlib/archive/refs/tags/v1.3.1.tar.gz"
ZSTD_URL = "https://github.com/facebook/zstd/archive/refs/tags/v1.5.6.tar.gz"
LIBXML2_URL = "https://download.gnome.org/sources/libxml2/2.13/libxml2-2.13.1.tar.xz"

# NATIVE SYSTEM TOOLCHAIN PATHS
HOST_CLANG = "/usr/bin/clang"
HOST_CLANGXX = "/usr/bin/clang++"
HOST_LLD = "/usr/bin/lld"

HOST_GCC = "/usr/bin/gcc"
HOST_GCCXX = "/usr/bin/g++"

def sync_upstream_chromium_llvm(destination):
    """Step 0: Invokes Chromium's native toolchain sync mechanism to align baseline tools and dependencies."""
    if not os.path.exists(CHROMIUM_UPDATE_SCRIPT):
        print(f"\u274c Error: Upstream sync hook missing at: {CHROMIUM_UPDATE_SCRIPT}")
        print("   Please ensure this script is placed inside a valid Chromium src repository structure.")
        sys.exit(1)

    print("--> Syncing baseline Chromium LLVM environment via update.py hook...")
    try:
        subprocess.check_call([
            sys.executable, CHROMIUM_UPDATE_SCRIPT, '--output-dir', str(destination)
        ])
        print("--> Upstream toolchain alignment synchronization complete.")
    except subprocess.CalledProcessError as e:
        print(f"\u274c Error: Upstream Chromium LLVM update script failed with exit code: {e.returncode}")
        sys.exit(1)

def resolve_gclient_sysroot():
    """Dynamically locates the native amd64 sysroot directory deployed by gclient sync."""
    linux_build_dir = os.path.join(CHROMIUM_DIR, 'build', 'linux')
    if not os.path.exists(linux_build_dir):
        print(f"\u274c Error: Chromium build/linux directory missing at: {linux_build_dir}")
        sys.exit(1)

    sysroot_pattern = re.compile(r'debian_.*_amd64-sysroot$')
    candidates = [
        os.path.join(linux_build_dir, d)
        for d in os.listdir(linux_build_dir)
        if sysroot_pattern.match(d) and os.path.isdir(os.path.join(linux_build_dir, d))
    ]

    if not candidates:
        print("\u274c Error: No active amd64 Debian sysroot found in build/linux/. Please verify 'gclient sync' completed successfully.")
        sys.exit(1)

    resolved_path = candidates[0]
    print(f"--> Dynamically Discovered Gclient Managed Sysroot: {resolved_path}")
    return resolved_path

def get_compilation_flags(sysroot_path, compiler_choice):
    """Generates compiler optimization and linker directives cleanly matched to the resolved sysroot target and compiler choice."""
    if compiler_choice == 'clang':
        cflags = f"-O3 -march=native -flto=thin -fwhole-program-vtables -fsplit-lto-unit -fno-semantic-interposition -fno-stack-protector -fno-unwind-tables -DNDEBUG --sysroot={sysroot_path} -fdata-sections -ffunction-sections -w"
        ldflags = "-fuse-ld=lld  -flto=thin -fwhole-program-vtables -Wl,--lto-O3 -Wl,--lto-CGO3 -Wl,-mllvm,-import-instr-limit=30 -Wl,--thinlto-jobs=all -Wl,-O2 -Wl,--gc-sections -Wl,--icf=all -w"
    else:
        cflags = f"-O3 -march=native -fno-semantic-interposition -fno-stack-protector -fno-unwind-tables -DNDEBUG --sysroot={sysroot_path} -fdata-sections -ffunction-sections -w  -pipe"
        ldflags = "-Wl,-O1 -Wl,--gc-sections -w"

    return cflags, ldflags

def discover_current_chromium_llvm_revision():
    """Parses Chromium's update.py configuration script to extract the target CLANG_REVISION upstream tag or ref."""
    if not os.path.exists(CHROMIUM_UPDATE_SCRIPT):
        print(f"\u274c Error: Upstream sync hook missing at: {CHROMIUM_UPDATE_SCRIPT}")
        sys.exit(1)

    print(f"--> Extracting runtime revision metrics from: {CHROMIUM_UPDATE_SCRIPT}")
    try:
        with open(CHROMIUM_UPDATE_SCRIPT, 'r', encoding='utf-8') as f:
            content = f.read()

        match = re.search(r"CLANG_REVISION\s*=\s*['\"]([^'\"]+)['\"]", content)
        if match:
            extracted_rev = match.group(1)
            print(f"--> Successfully resolved targeted compiler tracking revision: {extracted_rev}")
            return extracted_rev
    except Exception as e:
        print(f"\u274c Error: Encountered exceptions reading signature blocks via update.py metadata: {e}")
        sys.exit(1)

    print("\u274c Error: Active toolchain metadata signatures are structured incorrectly. Unable to extract revision.")
    sys.exit(1)

def manage_local_checkout(skip_checkout=False):
    """Initializes, updates, cleans, and pins the LLVM git tree state to mirror Chromium targets."""
    if skip_checkout:
        print("--> [--skip-checkout] active: Preserving your local third_party/llvm tree.")
        return

    target_revision = discover_current_chromium_llvm_revision()

    if not os.path.exists(LLVM_DIR):
        print(f"--> Directory {LLVM_DIR} missing. Initializing checkout clone via upstream remote...")
        os.makedirs(os.path.dirname(LLVM_DIR), exist_ok=True)
        try:
            subprocess.check_call(['git', 'clone', LLVM_GIT_URL, LLVM_DIR])
        except subprocess.CalledProcessError as e:
            print(f"\u274c Error: Performing initial checkout of the target LLVM tree failed: {e}")
            sys.exit(1)

    if not os.path.exists(os.path.join(LLVM_DIR, '.git')):
        print(f"\u26a0\ufe0f Warning: {LLVM_DIR} contains assets but lacks a valid .git context wrapper.")
        print("--> Moving conflicting folder aside and re-initializing clean clone layout...")
        backup_dir = f"{LLVM_DIR}_old_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.rename(LLVM_DIR, backup_dir)
        try:
            subprocess.check_call(['git', 'clone', LLVM_GIT_URL, LLVM_DIR])
        except subprocess.CalledProcessError as e:
            print(f"\u274c Error: Secondary fallback checkout verification failed: {e}")
            sys.exit(1)

    print("--> Synchronizing repository trackers and matching revision anchors...")
    try:
        subprocess.check_call(['git', 'remote', 'set-url', 'origin', LLVM_GIT_URL], cwd=LLVM_DIR)
        subprocess.check_call(['git', 'clean', '-ffd'], cwd=LLVM_DIR)
        subprocess.check_call(['git', 'checkout', '-f', '--', '.'], cwd=LLVM_DIR)

        print("--> Downloading objects, tags, and references from tracking remote...")
        subprocess.check_call(['git', 'fetch', 'origin', '--tags'], cwd=LLVM_DIR)

        print(f"--> Forcing HEAD checkout assignment to alignment revision: {target_revision}")
        try:
            subprocess.check_call(['git', 'checkout', '-f', target_revision], cwd=LLVM_DIR)
        except subprocess.CalledProcessError:
            print(f"\u26a0\ufe0f Warning: Direct checkout of '{target_revision}' failed. Attempting fetch of target reference directly...")
            subprocess.check_call(['git', 'fetch', 'origin', target_revision], cwd=LLVM_DIR)
            subprocess.check_call(['git', 'checkout', '-f', 'FETCH_HEAD'], cwd=LLVM_DIR)

        active_rev = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=LLVM_DIR).decode().strip()
        print(f"--> Git synchronization pass complete. Repository stabilized at: {active_rev}")

    except subprocess.CalledProcessError as e:
        print(f"\u274c Error: Git execution management failures occurred during repository alignment steps: {e}")
        sys.exit(1)

def verify_ccache():
    """Validates that ccache is globally available on the system path."""
    ccache_path = shutil.which('ccache')
    if not ccache_path:
        print("\u274c Error: 'ccache' executable not found on the system $PATH.")
        print("   Please install ccache via your system package manager before using --ccache.")
        sys.exit(1)
    return ccache_path

def verify_and_get_toolchain(compiler_choice):
    """Ensures chosen host toolchain compilers are present and maps target executable destinations."""
    if compiler_choice == 'gcc':
        if not os.path.exists(HOST_GCC) or not os.path.exists(HOST_GCCXX):
            print(f"\u274c Error: GCC Toolchain missing at {HOST_GCC} or {HOST_GCCXX}")
            sys.exit(1)
        print("--> Selected Toolchain Build Driver: GCC")
        return HOST_GCC, HOST_GCCXX
    else:
        if not os.path.exists(HOST_CLANG) or not os.path.exists(HOST_CLANGXX):
            print(f"\u274c Error: Clang Toolchain missing at {HOST_CLANG} or {HOST_CLANGXX}")
            sys.exit(1)
        print("--> Selected Toolchain Build Driver: Clang/LLVM")
        return HOST_CLANG, HOST_CLANGXX

def build_custom_dependencies(sysroot_path, cflags, ldflags, cc, cxx, ccache_bin=None):
    """Downloads and compiles static versions of dependencies with forced position-independent compilation rules."""
    if os.path.exists(DEPS_SRC_DIR):
        shutil.rmtree(DEPS_SRC_DIR)
    if os.path.exists(DEPS_INSTALL_DIR):
        shutil.rmtree(DEPS_INSTALL_DIR)

    os.makedirs(DEPS_SRC_DIR, exist_ok=True)
    os.makedirs(DEPS_INSTALL_DIR, exist_ok=True)

    def download_and_extract(url, name):
        ext = ".tar.xz" if url.endswith(".tar.xz") else ".tar.gz"
        archive_path = os.path.join(DEPS_SRC_DIR, f"{name}{ext}")
        print(f"--> Downloading {name}...")
        urllib.request.urlretrieve(url, archive_path)
        subprocess.check_call(['tar', '-xf', archive_path, '-C', DEPS_SRC_DIR])
        extracted_dir = [d for d in os.listdir(DEPS_SRC_DIR) if d.startswith(name) and os.path.isdir(os.path.join(DEPS_SRC_DIR, d))][0]
        return os.path.join(DEPS_SRC_DIR, extracted_dir)

    suppression_args = ['-Wno-author', '-DCMAKE_SUPPRESS_DEVELOPER_WARNINGS=ON']
    if ccache_bin:
        suppression_args += [
            f'-DCMAKE_C_COMPILER_LAUNCHER={ccache_bin}',
            f'-DCMAKE_CXX_COMPILER_LAUNCHER={ccache_bin}'
        ]

    # 1. Build ZLIB
    zlib_path = download_and_extract(ZLIB_URL, "zlib")
    zlib_build = os.path.join(zlib_path, 'build')
    os.makedirs(zlib_build, exist_ok=True)
    print(f"--> Building static ZLIB against layout sysroot...")
    subprocess.check_call([
        'cmake', '-G', 'Ninja', '..',
        f'-DCMAKE_SYSROOT={sysroot_path}',
        f'-DCMAKE_C_COMPILER={cc}',
        f'-DCMAKE_INSTALL_PREFIX={DEPS_INSTALL_DIR}',
        f'-DCMAKE_C_FLAGS={cflags}',
        f'-DCMAKE_EXE_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_SHARED_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_MODULE_LINKER_FLAGS={ldflags}',
        '-DBUILD_SHARED_LIBS=OFF',
        '-DCMAKE_POSITION_INDEPENDENT_CODE=ON',
        '-DCMAKE_MAKE_PROGRAM=/usr/bin/ninja'
    ] + suppression_args + ([f'-DCMAKE_LINKER={HOST_LLD}'] if ldflags else []), cwd=zlib_build)
    subprocess.check_call(['ninja', 'install'], cwd=zlib_build)

    # 2. Build ZSTD
    zstd_path = download_and_extract(ZSTD_URL, "zstd")
    zstd_build = os.path.join(zstd_path, 'build', 'cmake', 'builddir')
    os.makedirs(zstd_build, exist_ok=True)
    print(f"--> Building static ZSTD against layout sysroot...")
    subprocess.check_call([
        'cmake', '-G', 'Ninja', '..',
        f'-DCMAKE_SYSROOT={sysroot_path}',
        f'-DCMAKE_C_COMPILER={cc}',
        f'-DCMAKE_CXX_COMPILER={cxx}',
        f'-DCMAKE_INSTALL_PREFIX={DEPS_INSTALL_DIR}',
        f'-DCMAKE_C_FLAGS={cflags}',
        f'-DCMAKE_CXX_FLAGS={cflags}',
        f'-DCMAKE_EXE_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_SHARED_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_MODULE_LINKER_FLAGS={ldflags}',
        '-DZSTD_BUILD_SHARED=OFF',
        '-DZSTD_BUILD_STATIC=ON',
        '-DZSTD_BUILD_PROGRAMS=OFF',
        '-DCMAKE_POSITION_INDEPENDENT_CODE=ON',
        '-DCMAKE_MAKE_PROGRAM=/usr/bin/ninja'
    ] + suppression_args + ([f'-DCMAKE_LINKER={HOST_LLD}'] if ldflags else []), cwd=zstd_build)
    subprocess.check_call(['ninja', 'install'], cwd=zstd_build)

    # 3. Build Static LIBXML2
    libxml2_path = download_and_extract(LIBXML2_URL, "libxml2")
    libxml2_build = os.path.join(libxml2_path, 'builddir')
    os.makedirs(libxml2_build, exist_ok=True)
    print(f"--> Building static LIBXML2 against layout sysroot...")
    subprocess.check_call([
        'cmake', '-G', 'Ninja', '..',
        f'-DCMAKE_SYSROOT={sysroot_path}',
        f'-DCMAKE_C_COMPILER={cc}',
        f'-DCMAKE_CXX_COMPILER={cxx}',
        f'-DCMAKE_INSTALL_PREFIX={DEPS_INSTALL_DIR}',
        f'-DCMAKE_C_FLAGS={cflags}',
        f'-DCMAKE_CXX_FLAGS={cflags}',
        f'-DCMAKE_EXE_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_SHARED_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_MODULE_LINKER_FLAGS={ldflags}',
        '-DBUILD_SHARED_LIBS=OFF',
        '-DCMAKE_POSITION_INDEPENDENT_CODE=ON',
        '-DLIBXML2_WITH_PYTHON=OFF',
        '-DLIBXML2_WITH_LZMA=OFF',
        '-DLIBXML2_WITH_ZLIB=OFF',
        '-DLIBXML2_WITH_ICU=OFF',
        '-DLIBXML2_WITH_TESTS=OFF',
        '-DLIBXML2_WITH_PROGRAMS=OFF',
        '-DCMAKE_MAKE_PROGRAM=/usr/bin/ninja'
    ] + suppression_args + ([f'-DCMAKE_LINKER={HOST_LLD}'] if ldflags else []), cwd=libxml2_build)
    subprocess.check_call(['ninja', 'install'], cwd=libxml2_build)

class LlvmBuildError(RuntimeError):
    """An expected LLVM installation or archive failure."""


@contextmanager
def toolchain_lock():
    # The builder is Linux-only. Keep the lock file so its inode remains stable.
    import fcntl

    parent = Path(OUTPUT_DIR).parent
    parent.mkdir(parents=True, exist_ok=True)
    with (parent / '.thorium-llvm.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise LlvmBuildError('another LLVM build is using this checkout') from error
        yield


def validate_toolchain(directory):
    directory = Path(directory)
    for name in ('clang', 'clang++', 'ld.lld', 'llvm-ar'):
        executable = directory / 'bin' / name
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise LlvmBuildError(f'incomplete LLVM installation: {executable}')
    if not (directory / 'lib/clang' / CLANG_VERSION).is_dir():
        raise LlvmBuildError(f'Clang {CLANG_VERSION} resource directory is missing: {directory}')
    if not (directory / 'cr_build_revision').is_file():
        raise LlvmBuildError(f'Chromium revision metadata is missing: {directory}')
    for name in ('clang', 'ld.lld'):
        subprocess.check_call([str(directory / 'bin' / name), '--version'])


def previous_installation():
    output = Path(OUTPUT_DIR)
    return output.with_name(output.name + '.thorium-previous')


def recover_installation():
    """Finish an interrupted directory swap before starting another build."""
    output = Path(OUTPUT_DIR)
    previous = previous_installation()
    for directory in (output, previous):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise LlvmBuildError(f'not a toolchain directory: {directory}')
    if not previous.exists():
        return
    if output.exists():
        # The new directory was published, but cleanup was interrupted. Verify
        # it before discarding the retained installation.
        validate_toolchain(output)
        shutil.rmtree(previous)
    else:
        print(f'--> Recovering previous LLVM installation: {previous}')
        os.replace(previous, output)


def publish_toolchain(staged):
    """Replace the live directory only after staging and validation succeed."""
    staged = Path(staged)
    output = Path(OUTPUT_DIR)
    previous = previous_installation()
    if previous.exists() or previous.is_symlink():
        raise LlvmBuildError(f'previous installation still requires recovery: {previous}')
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise LlvmBuildError(f'not a toolchain directory: {output}')
    validate_toolchain(staged)
    try:
        if output.exists():
            os.replace(output, previous)
        os.replace(staged, output)
    except BaseException:
        # Handle cancellation as well as filesystem errors. The backup lives
        # outside the temporary directory, so a failed rollback remains recoverable.
        if previous.exists() and not output.exists():
            try:
                os.replace(previous, output)
            except OSError as error:
                raise LlvmBuildError(
                    f'could not restore the previous toolchain; retained at {previous}: {error}'
                ) from error
        raise
    if previous.exists():
        shutil.rmtree(previous)


def read_clang_package_revision(stamp):
    """Read the package pin; trailing comma-separated entries are target OSes."""
    try:
        return Path(stamp).read_text(encoding='utf-8').partition(',')[0].strip()
    except (OSError, UnicodeError):
        return ''


def preserve_chromium_files(staged, baseline):
    """Copy baseline files, falling back only to an installation of the same pin."""
    staged, baseline = Path(staged), Path(baseline)
    current = Path(OUTPUT_DIR)
    baseline_stamp = baseline / 'cr_build_revision'
    revision = read_clang_package_revision(baseline_stamp)
    if not revision:
        raise LlvmBuildError(f'missing or unreadable Clang package revision: {baseline_stamp}')
    current_matches = read_clang_package_revision(current / 'cr_build_revision') == revision
    resources = Path('lib/clang') / CLANG_VERSION
    protected = (
        resources / 'lib/windows',
        resources / 'share/cfi_ignorelist.txt',
    )
    # Legacy loose backups were not saved transactionally with their revision
    # marker, so that marker cannot establish their provenance. Leave them intact.
    for relative in protected:
        source = baseline / relative
        if not source.exists() and current_matches:
            source = current / relative
        if not source.exists():
            continue
        destination = staged / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, destination, dirs_exist_ok=True, symlinks=True)
        else:
            shutil.copy2(source, destination)
    # Always use the newly synchronized pin, never a stale backup's revision.
    shutil.copy2(baseline_stamp, staged / 'cr_build_revision')


def run_cmake_and_build(sysroot_path, cflags, ldflags, cc, cxx, destdir, ccache_bin=None):
    """Step 2: Highly optimized LLVM build configuration pass. Libxml2 completely enabled, zstd/zlib forced static."""
    build_dir = os.path.join(CHROMIUM_DIR, 'third_party', 'llvm-bootstrap')
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)

    cmake_args = [
        'cmake',
        '-G', 'Ninja',
        '-DCMAKE_MAKE_PROGRAM=/usr/bin/ninja',
        '-DCMAKE_SUPPRESS_DEVELOPER_WARNINGS=ON',
        '-DCMAKE_NO_SYSTEM_FROM_IMPORTED=ON',

        '-DCMAKE_BUILD_TYPE=Release',
        f'-DCMAKE_INSTALL_PREFIX={OUTPUT_DIR}',
        f'-DCMAKE_SYSROOT={sysroot_path}',
        f'-DCMAKE_C_COMPILER={cc}',
        f'-DCMAKE_CXX_COMPILER={cxx}',

        f'-DCMAKE_C_FLAGS={cflags}',
        f'-DCMAKE_CXX_FLAGS={cflags}',
        f'-DCMAKE_EXE_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_SHARED_LINKER_FLAGS={ldflags}',
        f'-DCMAKE_MODULE_LINKER_FLAGS={ldflags}',

        '-DLLVM_ENABLE_ASSERTIONS=OFF',
        '-DLLVM_ENABLE_PIC=ON',
        '-DLLVM_TARGETS_TO_BUILD=X86',
        '-DLLVM_ENABLE_PROJECTS=clang;lld;polly',
        '-DLLVM_ENABLE_RUNTIMES=compiler-rt',

        '-DLLVM_ENABLE_LIBEDIT=OFF',
        '-DLLVM_ENABLE_MALLINFO=OFF',
        '-DHAVE_MALLINFO2=0',
        '-DHAVE_ARC4RANDOM=0',

        # Force ON Libxml2 configuration and map paths directly to our static build
        '-DLLVM_ENABLE_LIBXML2=FORCE_ON',
        f'-DLIBXML2_LIBRARY={os.path.join(DEPS_INSTALL_DIR, "lib", "libxml2.a")}',
        f'-DLIBXML2_INCLUDE_DIR={os.path.join(DEPS_INSTALL_DIR, "include", "libxml2")}',

        # AIRTIGHT STATIC OVERRIDES FOR COMPRESSION LAYER
        '-DLLVM_ENABLE_ZSTD=FORCE_ON',
        f'-Dzstd_LIBRARY={os.path.join(DEPS_INSTALL_DIR, "lib", "libzstd.a")}',
        f'-Dzstd_INCLUDE_DIR={os.path.join(DEPS_INSTALL_DIR, "include")}',

        '-DLLVM_ENABLE_ZLIB=FORCE_ON',
        f'-DZLIB_LIBRARY={os.path.join(DEPS_INSTALL_DIR, "lib", "libz.a")}',
        f'-DZLIB_INCLUDE_DIR={os.path.join(DEPS_INSTALL_DIR, "include")}',

        # Bind the standard libraries statically to completely break system dependencies
        '-DLLVM_STATIC_LINK_CXX_STDLIB=ON',

        '-DLLVM_BUILD_INSTRUMENTED=OFF',

        # Performance stripping directives
        '-DCOMPILER_RT_BUILD_SANITIZERS=OFF',
        '-DCOMPILER_RT_BUILD_PROFILE=ON',
        '-DCOMPILER_RT_BUILD_MEMPROF=OFF',
        '-DCOMPILER_RT_BUILD_CTX_PROFILE=OFF',
        '-DCOMPILER_RT_BUILD_ORC=OFF',
        '-DCOMPILER_RT_BUILD_XRAY=OFF',
        '-DCOMPILER_RT_DEFAULT_TARGET_ONLY=ON',
    ]

    # Flags specific to the Clang build driver
    if 'clang' in os.path.basename(cc):
        cmake_args += [
            '-DLLVM_ENABLE_LTO=Thin',
            '-DLLVM_PARALLEL_LINK_JOBS=16',
            '-DLLVM_BUILD_LLVM_DYLIB=ON',
            '-DLLVM_LINK_LLVM_DYLIB=ON',
        ]

    if ldflags:
        cmake_args.append(f'-DCMAKE_LINKER={HOST_LLD}')

    if ccache_bin:
        print(f"--> Enabling ccache execution wrapper via: {ccache_bin}")
        cmake_args += [
            f'-DCMAKE_C_COMPILER_LAUNCHER={ccache_bin}',
            f'-DCMAKE_CXX_COMPILER_LAUNCHER={ccache_bin}'
        ]

    cmake_args.append(os.path.join(LLVM_DIR, 'llvm'))
    print(f"--> Configuring Stripped LLVM via Designated Toolchain...")
    subprocess.check_call(cmake_args, cwd=build_dir)

    print("--> Compiling and Installing Optimized LLVM...")
    # Keep the final prefix embedded in LLVM, but redirect installation into
    # a same-filesystem staging tree using CMake's DESTDIR support.
    environment = os.environ.copy()
    environment['DESTDIR'] = str(destdir)
    subprocess.check_call(
        ['numactl', '--interleave=all', 'ninja', 'install'],
        cwd=build_dir, env=environment,
    )
    print("--> LLVM build and install completed.")

    # Create a relative symlink mapping mt.exe to llvm-mt for the Chromium build system toolchain
    staged = Path(destdir) / Path(OUTPUT_DIR).relative_to('/')
    output_bin_dir = staged / 'bin'
    llvm_mt_path = os.path.join(output_bin_dir, 'llvm-mt')
    mt_exe_path = os.path.join(output_bin_dir, 'mt.exe')

    if os.path.exists(llvm_mt_path):
        print("--> Generating mt.exe symlink wrapper for Chromium toolchain integration...")
        if os.path.exists(mt_exe_path) or os.path.islink(mt_exe_path):
            os.remove(mt_exe_path)
        os.symlink('llvm-mt', mt_exe_path)
    return staged


def create_distribution_archive(target_output_dir):
    """Publish a complete archive; preserve any earlier archive on failure."""
    source = Path(OUTPUT_DIR)
    target = Path(target_output_dir).resolve()
    if not source.is_dir():
        raise LlvmBuildError(f'cannot archive missing toolchain: {source}')
    if target.is_relative_to(source.resolve()):
        raise LlvmBuildError('archive output directory must be outside the toolchain')
    target.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime('%Y%m%d')
    archive = target / f'chromium-custom-llvm-{platform.machine()}-{timestamp}.tar.xz'
    print(f'--> Compressing toolchain: {archive}')
    with tempfile.TemporaryDirectory(prefix='.thorium-llvm-archive-', dir=target) as temporary:
        staged = Path(temporary) / archive.name
        subprocess.check_call([
            'tar', '-cJf', str(staged), '-C', str(source.parent), source.name
        ])
        os.replace(staged, archive)
    print(f'--> Archive created: {archive}')
    return archive


def build_toolchain(args):
    cc, cxx = verify_and_get_toolchain(args.compiler)
    ccache_bin = verify_ccache() if args.ccache else None
    with toolchain_lock():
        recover_installation()
        with tempfile.TemporaryDirectory(
            prefix='.thorium-llvm-', dir=Path(OUTPUT_DIR).parent
        ) as temporary:
            temporary = Path(temporary)
            baseline = temporary / 'baseline'
            sync_upstream_chromium_llvm(baseline)
            sysroot_path = resolve_gclient_sysroot()
            cflags, ldflags = get_compilation_flags(sysroot_path, args.compiler)
            manage_local_checkout(skip_checkout=args.skip_checkout)
            build_custom_dependencies(sysroot_path, cflags, ldflags, cc, cxx, ccache_bin=ccache_bin)
            staged = run_cmake_and_build(
                sysroot_path, cflags, ldflags, cc, cxx,
                temporary / 'install', ccache_bin=ccache_bin,
            )
            preserve_chromium_files(staged, baseline)
            publish_toolchain(staged)
        # Keep dependency sources on build/publication failure for diagnosis.
        if os.path.exists(DEPS_SRC_DIR):
            shutil.rmtree(DEPS_SRC_DIR)
        if args.archive_out:
            create_distribution_archive(args.archive_out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chromium-src', type=environment_path, metavar='DIR', default=default_chromium_src(),
                        help=CHROMIUM_SRC_HELP)
    parser.add_argument('--dry-run', action='store_true',
                        help="Validate the checkout and show build settings without downloading or building.")
    parser.add_argument('--compiler', choices=['clang', 'gcc'], default='clang',
                        help="Choose the host compiler toolchain backend driver to build LLVM. Default is 'clang'.")
    parser.add_argument('--skip-checkout', action='store_true',
                        help="Skip updating or changing the third_party/llvm local checkout directory.")
    parser.add_argument('--ccache', action='store_true',
                        help="Enable ccache compilation acceleration for dependencies and LLVM bootstrap phases.")
    parser.add_argument('--archive-out', type=environment_path, metavar='DIR', default=None,
                        help="Compress the built LLVM environment into a redistributable tar.xz archive inside the specified directory.")
    args = parser.parse_args(argv)

    if platform.system() != 'Linux' or platform.machine().lower() not in ('x86_64', 'amd64'):
        parser.error('this builder requires an x86-64 Linux host and an amd64 sysroot')
    configure_paths(args.chromium_src)
    if not os.path.isfile(os.path.join(CHROMIUM_DIR, 'BUILD.gn')) or not os.path.isfile(CHROMIUM_UPDATE_SCRIPT):
        parser.error(f'not a Chromium src checkout: {CHROMIUM_DIR}')
    if args.archive_out:
        args.archive_out = os.path.abspath(os.path.expanduser(args.archive_out))
        if Path(args.archive_out).resolve().is_relative_to(Path(OUTPUT_DIR).resolve()):
            parser.error('archive output directory must be outside the toolchain')
    if args.dry_run:
        print(f"Chromium source: {CHROMIUM_DIR}")
        print(f"Host compiler: {args.compiler}")
        print(f"LLVM source: {LLVM_DIR}")
        print(f"LLVM install: {OUTPUT_DIR}")
        print("LLVM checkout: " + ("reuse" if args.skip_checkout else "sync to Chromium revision"))
        print("ccache: " + ("enabled" if args.ccache else "disabled"))
        if args.archive_out:
            print(f"Archive directory: {args.archive_out}")
        return 0

    try:
        build_toolchain(args)
    except subprocess.CalledProcessError as error:
        print(f'error: command failed with exit code {error.returncode}: {error.cmd}', file=sys.stderr)
        return normalize_exit_status(error.returncode)
    except (LlvmBuildError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('error: LLVM build interrupted', file=sys.stderr)
        return 130
    print('\nLLVM build completed successfully.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
