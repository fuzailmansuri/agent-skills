# SystemUI and Launcher integration

Identify the actual branch implementation first: Views, Compose, Shell, SurfaceControl,
Launcher3 and vendor extensions vary by release. Trace the component's state owner,
lifecycle, settings source and resource overlays before adding another path.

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
  flags. Dual Shade (`QuickSettingsShadeOverlay`) and Single Shade (`QSFragmentCompose` /
  `QuickQuickSettings` / `QuickSettingsContent`) render separate Compose trees: wire
  brightness visibility/position/style, accent fill, circular tile shape and spacing
  through shared settings state so both modes match cleanly.
- When adding constructor dependencies to SystemUI Compose ViewModels or controllers,
  update every corresponding `*Kosmos.kt` factory fixture in `tests/` so SystemUI test
  targets continue to compile.
- Lockscreen `BcSmartspace` clock/date/weather cards depend on concrete Dagger bindings in
  `SystemUIModule` (`KeyguardSmartspaceStartable` in `@IntoMap`, `BcSmartspaceConfigPlugin`,
  `BcSmartspaceDataPlugin`, and DATE/WEATHER/DREAM/GLANCEABLE_HUB providers) as well as
  flags and overlays. No-op stubs or missing bindings silently suppress clock-area weather.
- Check wallpaper/home blur flag interactions (`app_compat_enable_blur_wallpaper_in_shell`
  vs `com.android.launcher3/blurred_home_animation`) against real recents/swipe gestures
  and HUD transitions (for example `ToNotificationsShadeTransition` `useMechanics` and HUN
  dismiss commit ordering in `LauncherProxyService`).
