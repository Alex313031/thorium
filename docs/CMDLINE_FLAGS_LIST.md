# Command-line switches

Chromium command-line switches are implementation details and change between
revisions. Thorium does not keep a copied switch database in this repository.

Useful references are:

- the current checked-out Chromium source, searched through
  [Chromium Code Search](https://source.chromium.org/chromium/chromium/src);
- the community-maintained [Chromium command-line switch
  list](https://peter.sh/experiments/chromium-command-line-switches/).

The community list is not an official Chromium specification and may not match
Thorium's exact Chromium revision. Confirm security-sensitive or
platform-specific switches in source before relying on them.

Thorium's development launch examples remain in
[`infra/DEV_CMDLINE_FLAGS.txt`](../infra/DEV_CMDLINE_FLAGS.txt). Some disable
security boundaries or alter profile behavior; use them only with disposable
test data.

The command line used by a running desktop build is shown on
`thorium://version` (or `chrome://version`). Flags exposed through
`thorium://flags` are experiments and do not necessarily map one-to-one to a
single command-line switch.

## Chrome brand compatibility

Open `chrome://flags/#chrome-brand-compatibility` (also available through
`thorium://flags`), enable **Chrome Brand Compatibility**, and restart Thorium.
The feature is disabled by default and applies to all profiles, including
Incognito and Guest windows, on desktop and Android.

For command-line control, use `--enable-features=ChromeBrandCompatibility`
or `--disable-features=ChromeBrandCompatibility`. Append the feature name to
an existing comma-separated feature list when using other feature overrides.
Fully exit Thorium before launching it with changed arguments.

When enabled, default UA Client Hints include `Google Chrome` alongside
`Chromium` and GREASE. Major and full versions come from the actual Chromium
version, and brand ordering follows Chromium's existing algorithm. HTTP headers,
page and worker JavaScript, and extension contexts use the same default metadata.
The traditional User-Agent string and platform information retain their existing
behavior. A valid `--user-agent` override takes precedence and keeps Chromium's
normal metadata handling; DevTools and WebContents UA overrides also retain
precedence.

This option addresses browser-brand checks. It does not guarantee that a site
will accept a login or that a native application will recognize the browser.

## WebRTC IP handling policy

Open `chrome://flags/#webrtc-ip-handling-policy` (also available through
`thorium://flags`) to select **WebRTC IP Handling Policy**, then restart Thorium.
The dropdown includes all four policies supported by the current Chromium
source, plus an option to keep the existing settings:

| Flag option | Policy value | Behavior |
| --- | --- | --- |
| Default | No command-line override | Uses the current profile settings; Thorium's built-in default is `default_public_and_private_interfaces`. |
| All interfaces (Chromium default) | `default` | Allows WebRTC to enumerate all network interfaces. |
| Default public and private interfaces | `default_public_and_private_interfaces` | Uses the default HTTP route and its associated private address. |
| Default public interface only | `default_public_interface_only` | Uses the default HTTP route without exposing local addresses. |
| Disable non-proxied UDP | `disable_non_proxied_udp` | Uses TCP unless the proxy supports UDP; does not expose local addresses. |

Explicit selections use Chromium's existing
`--webrtc-ip-handling-policy=<policy value>` switch and its normal preference
precedence. Mandatory enterprise policy and extension settings take precedence
over the flag. Site-specific WebRTC IP handling policies continue to apply.
Selecting **Default** removes the flag's override without changing saved
profile preferences. This controls WebRTC networking; it does not disable
WebRTC itself.
