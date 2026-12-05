# Device tree and HAL review

## Compare the correct baselines

Choose a known-good reference with compatible hardware, firmware, Android base and
interface versions. A shared or related SoC is a useful search lead, not sufficient
reason to transplant tuning or drivers. Pin both sides and compare by subsystem.

Trace each proposed difference through consumers and build/runtime selection. Check
whether the target already implements the behavior differently. Preserve upstream
authorship for an actual port; explain original adaptations separately.

## Subsystem questions

- **Display:** which driver, panel mode, compositor path and power policy are active?
  Verify property readers and panel calibration. Never prescribe a CPU mask, HBM
  table, scheduler setting or HWC property from another device without evidence and
  comparable measurements.
- **Vibrator:** verify ioctl numbers, payload layouts and lifecycle against the
  exact driver. A command supported by one revision may fail on another. Check
  overlapping on/perform/compose requests, cancellation and callback ownership.
- **Audio/Bluetooth:** trace the selected HAL backend, policy imports, codec support,
  offload configuration and property format. Verify indirect consumers before
  removing apparently unused XML or libraries.
- **Camera/sensors:** preserve per-unit calibration and persistent data. Identify
  the actual reader/writer domains and nodes before changing labels or ownership.
- **Kernel:** check matching build configs, modules, KMI, DTB/DTBO selection and
  packaging; kernel repositories may be split in the manifest.

## Integration checks

Follow each installed service through `PRODUCT_PACKAGES`, Soong namespaces and
visibility, install partition, init configuration, executable label/domain, interface
registration, VINTF declaration and client expectation. Account for conditional
product/SKU configuration and generated files.

For policy, distinguish type declarations from object mappings and permissions.
Use a narrow exact, prefix or regex rule according to the relevant format and
required instances. A heuristic AVC helper is not a policy compiler.

For overlays, verify target package, resource names, overlayable policy, product
selection and configuration precedence. For properties, find the reader and writer
at this revision. For binaries, consider dynamic loading and service discovery in
addition to direct linker dependencies.

Only remove an entry after establishing it is unused in supported configurations.
A failed text search or `--orphans` result alone is insufficient. Preserve unrelated
changes. Report each proposed removal's consumer search and remaining uncertainty.

Use `preflight.py` for selected static errors, then review its limits and the raw
diff. Validate compilation, boot, regressions and performance separately when the
necessary environment and task authorization are available.

## Build configuration

- Product config is evaluated before `BoardConfig.mk`. A variable guarding
  `PRODUCT_*` or read by a common product makefile belongs in product config. When a
  guard seems ignored, print its value at the include site with a temporary
  `$(warning ...)` and look for a second include path; verify with `get_build_var`
  and the VINTF manifests in target-files.
- Product-partition props override system props of the same key; set the one that wins.
  `PRODUCT_*_PROPERTIES` values cannot contain spaces. `PRODUCT_COPY_FILES` keeps the
  first rule for a destination.
- Keep ROM-specific logic in the device or product layer, not shared vendor config.
- When moving a tree to another ROM base, confirm every prop and init override has a
  reader or producer there; base-specific props silently do nothing elsewhere.

## Blobs and prebuilts

- Take an app and its HAL/driver blobs from the same firmware build, and prebuilt
  platform apps from a dump matching the ROM's platform build ID, with their
  privapp-permission and sysconfig XMLs. Verify hashes against the stock dump, not
  version labels in commit messages; when the extraction source changes release,
  compare hashes, not just package names.
- After updating part of a blob set, resolve every undefined symbol of the updated
  libraries and their other consumers against the built image (`blob-intel.py` is a
  start). File presence is not enough.
- Soong `shared_libs` on a prebuilt does not add `DT_NEEDED`. Attach shims with an
  extraction fixup (`--add-needed`) and confirm with `readelf -d`. A new default
  argument changes the mangled symbol.
- `extract-files.py --regenerate_makefiles` overwrites hand edits. Regenerate into a
  scratch copy and apply only the intended diff. `setup-makefiles.py` may only wrap it;
  run it as an executable.
- A blob that differs from stock may be deliberate; check fixups before restoring it.
  When a vendor app hides features, diff its feature props against stock firmware of
  the same app version. Trace consumers before calling a vendor app bloat.

## Android 17 SELinux and Video-Mode Display Pitfalls

- Apps targeting SDK <= 36 run in versioned domains such as `priv_app_36` and
  `platform_app_36` on Android 17, so SoC `sepolicy_vndr` rules written for unversioned
  `priv_app` / `platform_app` (`hal_client_domain`, `get_prop`) must be mirrored explicitly
  for `*_36` domains in device policy.
- System-UID helper apps using isolated domains (via `extra_system_uid_app_domain(...)`) do
  not inherit `system_app` permissions from `sepolicy_vndr`; inspect real binder/service
  denials (such as QSPM HAL client access or allowed `service_manager find` services) and
  verify under SELinux enforcing (`user` build) because `permissive` logs often hit audit
  rate limits and hide enforcing breakages.
- A release flag can move an API onto a new system service. Apps in a custom domain
  with a curated service list then get a null binder; add the specific rule the AVC
  and flag justify instead of null-guarding one caller.
- When debugging video-mode panel flicker under adaptive colors or low-FPS transitions,
  check HWC dumps, `GetSupportedBitClkRate` zero-rate handling, and idle-fallback props
  (`vendor.display.idle_time`, `vendor.display.enable_allow_idle_fallback`) rather than
  mutating SurfaceFlinger composition/WFD properties blindly.
