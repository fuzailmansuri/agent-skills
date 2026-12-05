# SystemUI, Settings and Launcher integration

Identify the actual branch implementation first: Views, Compose, Shell, SurfaceControl,
Launcher3 and vendor extensions vary by release. Trace the component's state owner,
lifecycle, settings source and resource overlays before adding another path.

Confirm which path is live before editing: read flag state from the built
`aconfig_flags.pb` (`aconfig dump-cache`) or the device (`aflags list`). A fix in an
inactive path is dead code. Before "fixing" a delay or default, rule out intentional
upstream behavior and inherited overlays.

Preserve the user's requested design. Do not impose a pill, feed style, corner radius,
refresh rate or another platform's appearance because a previous task used it.

For layout changes, check relevant orientations, density/font scales, cutouts, insets,
RTL, accessibility, navigation modes and collapsed/expanded states. For gesture or
animation changes, check interruption, cancellation and state synchronization using
the primitives already supported by the branch.

Measure frame timing on the target before claiming a performance improvement. Separate
app, compositor, wallpaper, thermal and input-path causes. A high refresh-rate setting
or smooth-looking emulator recording is not proof of meeting device frame deadlines.
If runtime inspection is unavailable, explain the static reasoning and remaining tests.

## Dual Shade, Split QS and Lockscreen Smartspace

- On AOSP/QSSI Android 17, Split/Dual Shade requires both
  `com.android.systemui/scene_container` and `com.android.systemui/dual_shade` aconfig
  flags. Dual Shade (`QuickSettingsShadeOverlay`) and Single Shade (`ShadeScene` /
  `QuickSettingsScene`, composing `QuickQuickSettings` / `QuickSettingsContent`) render
  separate Compose trees: wire brightness visibility/position/style, accent fill,
  circular tile shape and spacing through shared settings state so both modes match.
  With `scene_container` on, `QSFragmentCompose` is not used. Composed-but-hidden
  copies of a control must not share one global state flag.
- Lockscreen `BcSmartspace` clock/date/weather cards depend on concrete Dagger bindings in
  `SystemUIModule` (`KeyguardSmartspaceStartable` in `@IntoMap`, `BcSmartspaceConfigPlugin`,
  `BcSmartspaceDataPlugin`, and DATE/WEATHER/DREAM/GLANCEABLE_HUB providers) as well as
  flags and overlays. No-op stubs or missing bindings silently suppress clock-area weather.
- Check wallpaper/home blur flag interactions (`app_compat_enable_blur_wallpaper_in_shell`
  vs `com.android.launcher3/blurred_home_animation`) against real recents/swipe gestures
  and HUD transitions (for example `ToNotificationsShadeTransition` `useMechanics` and HUN
  dismiss commit ordering in `LauncherProxyService`).
- Release configs inherit flags along their chain. When two builds behave differently,
  diff their effective flags; capture the motion before flipping one (an inherited flag
  is a lead until a capture confirms it).

## Flags and settings plumbing

- Read-only aconfig flags cannot back a runtime toggle, and some classes resolve
  resources once at class init. A user toggle needs its own setting read where the UI
  is drawn. SystemUI can only use exported framework resources (`java_symbol`).
- A new setting needs: the `Settings` constant (readable), SettingsProvider validator
  and backup entry, a SystemUI observer (existing settings repository helpers or an
  all-users observer), and the Settings preference. Check whether the screen is a
  Kotlin catalyst screen or XML first; copy a preference on the same store.
- Constructor dependencies added to SystemUI view models or controllers need matching
  `*Kosmos.kt` fixtures and test updates so test targets still compile.
- Fresh-install defaults belong in the device's SettingsProvider overlay and apply only
  to settings not yet written. A stock dump's generated SettingsProvider RRO shows
  the OEM defaults.

## Theming, fonts and plugins

- A dark or pure-black override must change the tokens windows actually use (on recent
  releases `surface_container*`, not only background/surface). Check resolved values
  with `cmd overlay lookup <pkg> <pkg>:color/<name>`.
- The Monet style lives in the `Secure.theme_customization_overlay_packages` JSON.
  Writers keep other fields and bump `_applied_timestamp`; the picker can rewrite it,
  and SystemUI resets styles outside its allowed list.
- Persistent processes keep the font map from process start. A system font change
  reaches SystemUI only after a restart; say so instead of claiming it applies live.
- Prebuilt SystemUI plugins (clock faces) must come from the same release as SystemUI.
  A new interface method causes `AbstractMethodError`; the plugin is disabled and the
  failure is persisted across OTA and package replacement for a while. Diagnose with
  `dumpsys activity service com.android.systemui/.SystemUIService KeyguardClockLog`.

## Checking UI work

- Drive a binder service before its UI works: `service call <name> <code> s16 '<arg>'`,
  where code is the method's 1-based position in the AIDL.
- On device: `input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard`, `uiautomator dump`
  for bounds, `cmd statusbar expand-settings`, `screenrecord` for animations.
  `screencap` is black while the screen is off; check `dumpsys power` wakefulness.
- Preview artwork: render drawables in light and dark before building, compare against
  a straight-on reference with an overlay, match the app's existing sibling style, and
  keep device-only changes in per-device resources. Label renders as renders.
- When asked what can be improved, read the shared code path end to end; shared-code
  bugs often outweigh cosmetic changes.
