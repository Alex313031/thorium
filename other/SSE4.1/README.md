# Thorium SSE4.1

This directory contains Thorium SSE4.1 release configurations:

- [`args_SSE4.1.gn`](args_SSE4.1.gn): Linux x64;
- [`win32_SSE4.1_args.gn`](win32_SSE4.1_args.gn): Windows x86;
- [`win64_SSE4.1_args.gn`](win64_SSE4.1_args.gn): Windows x64.

The files select `thorium_x86_profile = "sse4_1"`, which requires SSE3, SSSE3,
and SSE4.1. It does not implicitly require SSE4.2, POPCNT, AVX, or AES. These
supplied configurations also disable optional WebRTC AVX2 code.

Prepare the Chromium tree with:

```shell
python3 setup.py
```

Use the default setup for this workflow. Select the actual
SSE4.1 CPU profile with `thorium_x86_profile = "sse4_1"` in GN; `setup.py` does
not install a GN args file. The build generates version-page text and Windows
`thor_ver` from that configuration. See
[product metadata](../../docs/ABOUT_GN_ARGS.md#generated-product-metadata).

CPU generation names are only examples, not compatibility guarantees. Use
[`check_simd.py`](../../check_simd.py) and consult the
[release profile guide](../../docs/ABOUT_RELEASES.md) before running the
result.
