# Build properties, process hooks and attestation

Trace the target tree's actual property reader or framework hook before editing it.
Record the relevant process, call order, product configuration and firmware build.
Do not invent a compatibility gate API or transplant one from a different branch.
If two hooks modify the same state, establish their ownership and execution order
before adding a guard; unrelated processes may need different treatment.

## Verify the correct state

`getprop` reads Android system properties. A process-local modification to Java
`android.os.Build` fields is different state and may require an authorized in-process
inspection or a controlled test to observe it. `/proc/<pid>/environ` contains the
process environment; it does not expose Android properties or Java Build fields.
A global property dump cannot prove a process-local hook ran.

## Keep claims about integrity precise

Build tags, fingerprints, verified boot, signing keys, patch levels, KeyMint/RKP and
Play Integrity verdicts are distinct mechanisms. Setting `release-keys`, copying a
fingerprint or hiding root does not create trusted signing or guarantee a verdict.
Preserve accurate firmware and security-patch provenance. Do not change reported
patch levels just to suppress an error without establishing the underlying mismatch.

For integrity-detector findings, separate what a `user` build with release keys
fixes from what could only be faked; do not fake hardware attestation. Identity
spoofing (model, manufacturer) can break vendor HALs that read those props. Change one
prop at a time; scope a fix to the affected processes, preferring a linked shim over
`LD_PRELOAD`, which can require policy that a neverallow forbids.

Use observed logs and, when available, the actual attestation or compatibility test
result to identify the failed layer. State what cannot be tested. Do not weaken
SELinux, disable validation, or alter attestation paths as a speculative workaround.
Scope experiments and cross-repository changes to the user's request and existing
branch model; do not invent a universal integration or merge policy.

## BuildFlavor, Kernel Host Hygiene and Storage Path Normalization

- In `build/soong/scripts/gen_build_prop.py`, `BuildFlavor` is computed from `DeviceProduct`
  before `PRODUCT_BUILD_PROP_OVERRIDES` runs `override_config`. Set `BuildFlavor` explicitly
  alongside `DeviceProduct` in `PRODUCT_BUILD_PROP_OVERRIDES` when renaming a product so
  `ro.build.flavor` matches `<DeviceProduct>-<variant>`.
- Sanitize `/proc/version` builder identity (`KBUILD_BUILD_USER` / `KBUILD_BUILD_HOST`) in
  the ROM kernel build task (`KERNEL_MAKE_FLAGS`) instead of editing kernel source trees;
  avoid `@` handles or hostnames that flag automated scanner heuristics.
- Check both `shouldBlockDirectoryFromTree` and `shouldHideDocument` / `isRestrictedPath` in
  `ExternalStorageProvider` so paths pass through NFD normalization and
  `DEFAULT_IGNORABLE_CODE_POINT` stripping (`CVE-2024-43093` ZWC / soft-hyphen bypasses).
- When a device ships its OEM camera package (`com.nothing.camera` or equivalent), exclude
  duplicate AOSP/custom camera packages (such as `Aperture`) via a product guard and align
  `vendor.camera.aux.packagelist` rather than shipping two competing camera apps.
