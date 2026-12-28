# Container tabs

Desktop container tabs are maintained in `other/container-tabs.patch` and
applied by the regular setup patch series.

Open `chrome://settings/people` and enable **Containers**. The feature is
opt-in. Links, tabs and the new-tab button have container menus; the profile
menu shows the active container and can reopen the current page in another
one. Names, icons and colors are configurable. New tabs can use the default
profile storage, a selected container, or a fresh temporary container.

The desktop feature switch is `chrome://flags/#thorium-containers`. Its default
keeps the feature available; the settings toggle above enables its controls.

Each container uses a separate Chromium `StoragePartition` for cookies and
site storage. This is not a separate browser profile: bookmarks, history,
extensions and browser preferences remain shared. Links and popups preserve
their source container; session restore, recently closed tabs and pinned
tabs retain their partition. Blob and filesystem URLs cannot be copied
across containers through these menus.

Temporary containers remain recoverable through recently closed tabs. Their
storage, and storage belonging to removed containers, is cleaned up at
startup only after no open or restorable tabs reference it. Turning off the
settings toggle hides creation controls without merging or reassigning
existing container tabs. Clear browsing data includes used container
partitions. Push messaging remains unavailable in non-default partitions,
following Chromium's current limitation.

The port uses `thorium.containers.*` preference keys. Android has no container
UI or container navigation/restore behavior. Shared metadata and serialization
helpers remain buildable there. M160 integration uses the current Lit settings
interfaces and tab menus.

In the prepared Chromium tree, browser integration lives in
`chrome/browser/containers`, UI in `chrome/browser/ui/containers`, and shared
components in `components/containers`. Internal paths, build labels and header
guards follow that layout; preference keys and stored container data are unchanged.

Sources and licenses are recorded in `third_party/container_tabs/README.chromium`
in the prepared tree. Original copyright notices are retained.

Localized strings reuse compatible Chromium translations where available.
The translation inventory supplies the remaining locales, identifies machine
translations, and includes reviewed Chinese wording.

Validation for this port covers patch replay, GN configuration and header
dependencies, resource declarations, translation coverage and placeholders.
No new regression tests were added. Compilation and runtime behavior still
need validation on the target desktop platforms.
