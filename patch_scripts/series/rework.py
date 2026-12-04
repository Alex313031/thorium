#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.
"""Apply the pinned Windows REWORK series after Thorium's selected patches."""

import csv
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile


# These two hashes identify files published by the withdrawn #345 adaptation.
WITHDRAWN_345 = {
    "base/process/launch_win.cc": "f6897fe8f32fbe1be98a49a3eca2c10dfd4ab28a0662f63c5625be01c6bd43aa",
    "remoting/host/win/launch_process_with_token.cc": "ae52501b4e2cea0b6e0f4d8d68b6eaaef03fba01785c8a29e36e617be0d8767b",
}

# Both fresh donor applications and trees prepared before the localization
# fix can reach these exact inputs to the final patch.
LOCALIZATION_INPUTS = {
    "chrome/browser/chrome_browser_main_win.cc": "70d6f8883bfe928c443ee5d1fab2d1f644b6feef7613bf47cfeb5918702d9921",
    "third_party/blink/renderer/platform/text/locale_win.cc": "34978e9f5d77fe89587ab3c47ddff262ddad893e861674bc340f57fd2b633b58",
}

# Postimages before the installer, font and locale-consumer repair. Older
# prepared trees can resume here without replaying donor patches.
LOCALE_CONSUMER_INPUTS = {
    "base/BUILD.gn": "78f57e987eb759b86761f60b801b8b60554153371f9a62422057d04c9696d0db",
    "base/i18n/win/preferred_languages.cc": "c36ae420d91385b5d89de382235fa6411cec480043906e050a1bd236f62ba7e0",
    "base/win/legacy_locale.h": "-",
    "chrome/installer/mini_installer/BUILD.gn": "28565aef0e6a332e57bd63ce0acb1856373714f4a6a25ed2fea26f81eca2729e",
    "chrome/installer/mini_installer/mini_installer.cc": "b2abe6cec24138e98dc33222ea623e5e808df359f705f8a51ac5d8e05a40d7a1",
    "chrome/installer/mini_installer/mini_installer_localization.cc": "29e7bdbb6d6a1aa2473134d1aa9888f93b6cd10976fbf6afd6e329948a0dd4bd",
    "content/browser/sandbox_support_win_impl.cc": "78c2d8e88f318eeb5f173e1e6383d83795d73dac7620d3a3b11b775945b79aa0",
    "third_party/blink/renderer/platform/text/locale_win.cc": "6d76efdd6d5f2130e19885ca0cbbcedd16b86f898e8ccbeccb97aa17757579a4",
    "ui/accessibility/platform/ax_platform_node_win.cc": "97458d70650ef50bd004353e5a585b705e51b63ddeae5cd6f79757d55e2f7881",
    "ui/base/l10n/l10n_util_win.cc": "d68ca43f357122d1bac4cd667797a7d85c94f538f42d9e51b1b5392ed2e52eef",
    "ui/base/l10n/l10n_util_win.h": "ee48d62b0b6abd8d76ac31befdf91fe40625b86febef1278491bcd80a84b3b08",
    "ui/views/corewm/tooltip_win.cc": "618372bb19b980d9203b59d8bd18e308c0049de485e55557fc54d2a84b6cd932",
}


LOCALE_RUNTIME_INPUTS = {
    "base/i18n/win/preferred_languages.cc": "e4086934160d816fb502962affb8e0f75d7ff9ce83796100036ad2d0a86a0000",
    "base/win/legacy_locale.h": "11d5a3767602b99b36036785a831bf5ff86b340fc073c46dd239e17b29335382",
    "chrome/installer/mini_installer/mini_installer_localization.cc": "c161995f2e08587242bfeb230f5610c2f7a0f7ba52ead3d210b9b2c2078a28b9",
    "content/browser/speech/tts_win.cc": "ca753f2fa4fc9d0a15ff43e3a43370c5767dacab1d0614be22eac501d45f6ea7",
    "sandbox/win/src/handle_closer_agent.cc": "00de1131a2142e667abe5616e17d6f93b92c7a986278bc8ac28782280ca99527",
    "third_party/icu/source/common/putil.cpp": "418b5adb8b6b137ec731d0cfc6686345996353004f0f982832fb3077cd945f2f",
    "third_party/icu/source/i18n/windtfmt.cpp": "46212636729c6f78544be687c8a65a59b99cc5642236044a4286563db256703a",
}

LOCALE_INTEGRATION_INPUTS = {
    "base/win/legacy_locale.h": "c98e639e36aa4217dd38572bcaa6e04f72a800dddd43cb579031a8994b1cd589",
    "chrome/browser/resources/settings/BUILD.gn": "f1dd99d29b3f16fd538895a27e08bb50ea102e07d3a9c3ba6ad7bcd9ae8f7c06",
    "chrome/browser/resources/settings/a11y_page/a11y_page.html.ts": "422af28370b79de6e526f5e8538f7e2572413a056620321e66f731111de28904",
    "chrome/browser/resources/settings/a11y_page/a11y_page.ts": "b0039c67df332dce846e157d8e4bdb856e4d3ff203561cdc9fc0fba36c068d49",
    "chrome/browser/resources/settings/a11y_page/a11y_page_index.html.ts": "541f304e8671cdc760eb8f0e7634d3b62a4b8797c1b00d96c7ed8ca1ed06f099",
    "chrome/browser/resources/settings/a11y_page/a11y_page_index.ts": "efc33981606e7f5ccce88ca2b5d09f7fda77f23dd64d412c0f3d9e264a1607e7",
    "components/system_cpu/cpu_probe_win.cc": "1dd3ebe61b16467b99a91810c6f6e5d3bfb7a3bfc1711005070c25589754d174",
    "ui/shell_dialogs/execute_select_file_win.cc": "6185b18b1064d0733a190f982e8d4d79f308b8e5301dd9dca453f9ef9fe97e66",
}

SANDBOX_TOKEN_INPUTS = {
    "base/win/access_token.cc": "85b31ed1d832416b535d500ba1234b66022c43b49c377726c562627cc7c6a96e",
    "sandbox/win/src/restricted_token.cc": "10d2cc36c17acd084a978ebed921f85838755a9df9fc78188babc794c4b732a7",
}

XP_CHILD_HANDLE_INPUTS = {
    "base/BUILD.gn": "cc6b4709c3fa3879a8cbce2f9243fe10d6712229ecdab93fbaab6ac848941ad1",
    "base/command_line.cc": "957c691eca413b824ae80b7fbba0b96d8ae55b6bd92ce7a27b89bfc312950dde",
    "base/memory/shared_memory_switch.cc": "f00cd09c7eb1dd1c8064423d90c2e08a87eac38f25d0b3d878a251a6ff934f06",
    "base/process/launch.h": "75263bf717008f128d047f8daa2091ce0da4f68b841cf8ec5983afd72d1d1ecb",
    "base/process/launch_win.cc": "49b8270ce3e7e981c8f97674593dd3aa7f839ec36d7db03403ff6bb3b2fa342a",
    "base/win/legacy_child_handles.cc": "-",
    "base/win/legacy_child_handles.h": "-",
    "chrome/common/logging_chrome.cc": "7d07b82b468c8671a24fce0fd0ba6b5f1c4677c96412f4560d972a769d9c297b",
    "content/shell/app/shell_main_delegate.cc": "6c0e9d6c800136310d20b78804756cb1efa52954920f3d0f5c2e24c848d1b9ec",
    "content/utility/utility_main.cc": "34845b650a2411cdbbdd80fa0f7239669a3dfb2beaed84f54f8811ef24e47057",
    "mojo/public/cpp/platform/platform_channel_endpoint.cc": "1e55998038cc137328ecac16b9b706895ea911d4c14a3f9db607b19278178eb6",
    "sandbox/policy/win/sandbox_win.cc": "d8bd509fbfaf044c66e5474b24c4d1b924f404040d7a6f74322b52397be05c68",
    "sandbox/win/src/broker_services.cc": "622bb7fd7e0d2bcd44b6faa154acdc5fafb5b7b720f77b0aa82e614b5309a3e7",
    "sandbox/win/src/process_mitigations.cc": "b46ef99aa5b5aed0955bd42810ebcc8a55f17c3a4fe5c0406d297215a68bc396",
    "sandbox/win/src/startup_information_helper.cc": "cdebbd18124dc93244e34c935b40bc52751662c9056518e4e5194886ae5a33c1",
    "sandbox/win/src/startup_information_helper.h": "51d2c68bfc969da1c07c94c13f40ed16d4476d66381735619396a9fbc702b827",
}

XP_INTEGRITY_INPUTS = {
    "content/app/sandbox_helper_win.cc": "877c187d3910e3d2a346f8f746190d1a08daaa63a384d6aa32708f530bf1b50a",
    "content/browser/gpu/gpu_process_host.cc": "40f874a03fdb5cfb8de54f2513053253fc43bf14b9826d1285f3355196f8fb9f",
    "content/browser/service_host/utility_sandbox_delegate_win.cc": "b6a75d00fd98b464c1fb4c303f5bb613f47c912061ad9380b5f241d87f451d5b",
    "sandbox/features.cc": "a4460ddbdce7bfb93f93dd240ea06846f615b2d40eea2f53ad35429480379913",
    "sandbox/features.h": "1d2a62bbf9f8303e496f085ad2587c067e3ad94758baf895e52c83da5dd257f7",
    "sandbox/policy/win/sandbox_win.cc": "6bf630b875617a0a366286053d8655277f15e01433a7b90d393cda9f2297c778",
}

VISTA_STARTUP_ATTRIBUTE_INPUTS = {
    "sandbox/win/src/process_mitigations.cc": "e01b469c1ab136dad156e34a96c4daf6aa9b08436a95351d70e4cf07a29a3363",
    "sandbox/win/src/sandbox_policy_base.cc": "59e74afd141402324af146b04550afe82a42aced74dfcceac4fc605fbca8e1c8",
    "sandbox/win/src/startup_information_helper.cc": "e48d6d68af80d38820259318ee2ca37d77e602b022e86a000d279afda67fa538",
}

REPAIRS = (
    (LOCALIZATION_INPUTS, "windows-localization.diff"),
    (LOCALE_CONSUMER_INPUTS, "windows-locale-consumers.diff"),
    (LOCALE_RUNTIME_INPUTS, "windows-locale-runtime.diff"),
    (LOCALE_INTEGRATION_INPUTS, "windows-locale-integration.diff"),
    ({"build/config/BUILDCONFIG.gn": "71be51cca1d24d575cb63ca271201018cce9bc547e245734d21c1bcfad139f27"},
     "windows-winwrap.diff"),
    (SANDBOX_TOKEN_INPUTS, "windows-sandbox-token.diff"),
    (XP_CHILD_HANDLE_INPUTS, "windows-xp-child-handles.diff"),
    (XP_INTEGRITY_INPUTS, "windows-xp-integrity.diff"),
    (VISTA_STARTUP_ATTRIBUTE_INPUTS, "windows-vista-startup-attributes.diff"),
)


def checked_path(root, name):
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts or ":" in name or "\\" in name:
        raise ValueError(f"invalid path in REWORK series: {name}")
    path = root / relative
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        raise ValueError(f"path leaves checkout: {path}")
    return path


def file_bytes(path):
    if not path.exists():
        return None
    return path.read_bytes()


def normalized(data):
    if data is None or b"\0" in data:
        return data
    return data.replace(b"\r\n", b"\n")


def digest(data):
    return hashlib.sha256(data).hexdigest() if data is not None else "-"


def pinned_input(path, expected):
    # Replay known outputs of earlier patch revisions from the same M159 pin.
    # Look up tracked files in their owning Git repository.
    if expected == "-":
        return None
    result = subprocess.run(
        ["git", "-C", str(path.parent), "show", f"HEAD:./{path.name}"],
        capture_output=True,
    )
    data = normalized(result.stdout)
    if result.returncode or digest(data) != expected:
        raise ValueError(f"{path}: cannot recover the pinned M159 input from Git")
    return data


def load_states(directory, sse2):
    states = {}
    with (directory / "file-states.tsv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            values = [row["input"], row["thorium"], row["rework"]]
            if sse2 and row["sse2_override"]:
                values = row["sse2_override"].split(",")
            if values == ["!"] * 3:
                continue
            start, regular, final = values
            if regular == "=":
                regular = start
            if final == "=":
                final = regular
            states[row["path"]] = (start, regular, final)
    return states


def load_donors(directory):
    patches = []
    with (directory / "series.tsv").open(encoding="utf-8", newline="") as stream:
        for index, row in enumerate(csv.DictReader(stream, delimiter="\t"), 1):
            if int(row["order"]) != index:
                raise ValueError(f"out-of-order REWORK entry {row['donor']}")
            if row["patch"] == "-":
                continue
            patch = checked_path(directory, row["patch"])
            data = patch.read_bytes()
            if digest(data) != row["patch_sha256"]:
                raise ValueError(f"REWORK patch SHA-256 mismatch: {patch.name}")
            if row["status"] == "upstream" and row["upstream_sha256"] != row["patch_sha256"]:
                raise ValueError(f"modified upstream patch: {patch.name}")
            patches.append((".", patch, data))
    return patches


def patch_sections(root, patch, data):
    for section in re.split(rb"(?m)(?=^diff --git )", data):
        if not section.startswith(b"diff --git "):
            continue
        # Binary Git diffs have only the diff --git path header.
        match = (re.search(rb"(?m)^\+\+\+ b/([^\r\n\t]+)", section)
                 or re.search(rb"(?m)^--- a/([^\r\n\t]+)", section)
                 or re.match(rb"diff --git a/.+? b/([^\r\n]+)", section))
        if not match:
            raise ValueError(f"missing path in {patch.name}")
        yield (PurePosixPath(root) / match[1].decode()).as_posix(), section


def apply_layer(stage, patches, pending, states, *, rework):
    for root, patch, data in patches:
        selected = []
        total = 0
        for name, section in patch_sections(root, patch, data):
            if name not in states:
                raise ValueError(f"{patch.name}: unrecorded target {name}")
            total += 1
            if name in pending:
                selected.append(section)
        if not total:
            raise ValueError(f"no Git diff in {patch.name}")
        if not selected:
            continue
        args = ["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
                "apply", "--no-index", "--whitespace=nowarn"]
        if rework:
            args.append("--ignore-space-change")
        if root != ".":
            args.append("--directory=" + root)
        # A recovered checkout can contain both completed and pending files.
        # On clean input pass the original patch to Git without rewriting it.
        if len(selected) == total:
            args.append(str(patch))
            content = None
        else:
            args.append("-")
            content = b"".join(selected)
        result = subprocess.run(args, cwd=stage, input=content, capture_output=True)
        if result.returncode:
            raise ValueError(f"{patch.name}: {os.fsdecode(result.stderr).strip()}")


def publish(path, result, original):
    # The staged bytes always use Git's text convention. Preserve an existing
    # CRLF checkout and its file permissions when replacing a text file.
    if result is None:
        path.unlink(missing_ok=True)
        return
    if (original and b"\0" not in original and b"\r\n" in original
            and b"\n" not in original.replace(b"\r\n", b"")):
        result = normalized(result).replace(b"\n", b"\r\n") if b"\0" not in result else result
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    descriptor, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(result)
        temporary.chmod(mode)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def apply(source_tree, thorium_root, ordinary, conditions, write):
    directory = thorium_root / "other/rework-windows"
    states = load_states(directory, "sse2" in conditions)
    with (directory / "previous-outputs.tsv").open(encoding="utf-8", newline="") as stream:
        previous_outputs = {(row["path"], row["sha256"]) for row in csv.DictReader(stream, delimiter="\t")}
    # setup.py subsequently synchronizes GRDs and copies the profile's version
    # label and, on Linux hosts, its wrapper. Accept those outputs on a rerun.
    with (directory / "setup-outputs.tsv").open(encoding="utf-8", newline="") as stream:
        prepared = {row["path"]: row["sha256"] for row in csv.DictReader(stream, delimiter="\t")
                    if row["profile"] == "all" or row["profile"] in conditions}
    donors = load_donors(directory)
    regular = [(e.apply_root, thorium_root / e.patch_path,
                (thorium_root / e.patch_path).read_bytes()) for e in ordinary]
    print(f"Checking {len(regular)} Thorium and {len(donors)} REWORK patches", flush=True)
    inputs = {}
    first_layer = set()
    withdrawn = set()
    resume_at = {}
    repair_inputs = {(name, sha): index for index, (hashes, _) in enumerate(REPAIRS)
                     for name, sha in hashes.items()}
    with tempfile.TemporaryDirectory(prefix="thorium-rework-") as temp:
        stage = Path(temp)
        for name, (start, mid, end) in states.items():
            path = checked_path(source_tree, name)
            data = normalized(file_bytes(path))
            actual = digest(data)
            if actual == end or actual == prepared.get(name):
                continue
            if actual == WITHDRAWN_345.get(name):
                withdrawn.add(name)
            elif (name, actual) in repair_inputs:
                resume_at[name] = repair_inputs[name, actual]
            elif (name, actual) in previous_outputs:
                data = pinned_input(path, start)
                if start != mid:
                    first_layer.add(name)
            elif actual not in (start, mid):
                raise ValueError(f"{name}: unexpected input {actual} (expected {start}, {mid} or {end})")
            elif actual != mid:
                first_layer.add(name)
            inputs[name] = actual
            if data is not None:
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        apply_layer(stage, regular, first_layer, states, rework=False)
        for name in first_layer:
            if digest(normalized(file_bytes(stage / name))) != states[name][1]:
                raise ValueError(f"{name}: unexpected intermediate Thorium output")
        apply_layer(stage, donors, inputs.keys() - withdrawn - resume_at.keys(), states, rework=True)
        if withdrawn:
            repair = directory / "repairs/withdraw-345.diff"
            apply_layer(stage, [(".", repair, repair.read_bytes())], withdrawn, states, rework=False)
        for index, (hashes, filename) in enumerate(REPAIRS):
            pending = {name for name in inputs.keys() & hashes.keys() if resume_at.get(name, 0) <= index}
            if pending:
                repair = directory / "repairs" / filename
                apply_layer(stage, [(".", repair, repair.read_bytes())], pending, states, rework=False)
        for name in inputs:
            if digest(normalized(file_bytes(stage / name))) != states[name][2]:
                raise ValueError(f"{name}: unexpected final REWORK output")
        if write:
            for name, initial in inputs.items():
                path = checked_path(source_tree, name)
                current = file_bytes(path)
                actual = digest(normalized(current))
                if actual == states[name][2]:
                    continue
                if actual != initial:
                    raise ValueError(f"{name}: input changed during patch application")
                publish(path, file_bytes(stage / name), current)
    print(f"Verified {len(states)} file states; {'updated' if write else 'pending'} {len(inputs)}")
