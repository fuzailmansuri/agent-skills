# Primary-Source Research & Android 16/17 Architecture

Verify every API, flag, property, path, and HAL contract against the pinned
target revision before editing. A declaration in source does not prove a target
builds, selects, or executes it.

## 1. Authoritative Lookup Workflow (No Full Clones)

Pin a branch, tag, or commit SHA before citing behavior. Record search limits
when a query or pagination cap leaves gaps.

| Source | How to query | Limits & notes |
|---|---|---|
| `source.android.com` / kernel docs | Official architecture, VINTF, SELinux, GKI, 16 KB, and `linkerconfig` specs | Verify the release section matches Android 16/17. |
| `cs.android.com` | Cross-repo symbol search, callers, and history | Index is a locator; verify the selected branch/tag. |
| `android.googlesource.com` | `PROJECT/+/REF/PATH?format=TEXT` (base64 raw), `?format=JSON` (metadata), `+log/REF/PATH?format=JSON` | Strip leading `)]}'` anti-XSSI line before JSON parsing; anonymous `+log` with path may return 401. |
| `git.codelinaro.org` | `/-/raw/REF/PATH` and GitLab API `api/v4/projects/clo%2Fla%2F<proj>/repository/commits?ref_name=<tag>&path=<file>` | `LA.QSSI.*`, `LA.VENDOR.*`, and `KERNEL.PLATFORM.*` tag numbers do not imply matched cross-repo releases. |
| AOSP / LineageOS Gerrit | `android-review.googlesource.com` / `review.lineageos.org`: `/changes/?q=...` (strip `)]}'`), `/changes/N/revisions/current/patch` | Pin patchset or merged SHA; open reviews are unmerged drafts. |
| GitHub maintainer repos | `gh api` for trees, contents, commits; `gh search code` | Code search indexes the default branch only; resolve target branches explicitly. |

### Android 16/17 Tree Map

- `frameworks/base`: Java services, SystemUI (`packages/SystemUI`), framework
  resources (`core/res`), `aconfig` flag declarations.
- `frameworks/native`: SurfaceFlinger, Binder, `libgui`, EGL/Vulkan glue.
- `hardware/interfaces`: Frozen AIDL (`.aidl`) and legacy HIDL (`.hal`) HAL
  definitions; check `versions_with_info` in `Android.bp`.
- `system/sepolicy`: Platform public/private policy, macros, `property_contexts`,
  `mac_permissions.xml`, neverallow tests.
- `system/core` & `system/linkerconfig`: `init`, `ueventd`, `lmkd`, `debuggerd`,
  and generated linker namespace configurations (`/linkerconfig`).
- `build/soong` & `build/make`: Soong modules, release/aconfig build flags,
  product config evaluation.
- `packages/modules/*`: Mainline APEX modules (Bluetooth, Media, Wi-Fi, ART, etc.).
- `vendor/<vendor>`: Prebuilt vendor blobs, VINTF fragments, vendor APEXes;
  proprietary QTI/SoC implementations live under CLO `clo/la/*` or vendor dumps.

## 2. Android 16 & Android 17 Platform Invariants

- **Build & feature flags:** Write Soong `Android.bp`; treat `Android.mk` as
  legacy migration debt. Gate runtime/build behavior with `aconfig` flags
  (`aconfig dump-cache` on artifacts, `aflags list` on device) rather than ad-hoc
  system properties. Filter SKU apps via `/product/etc/sysconfig/sku_<name>/`
  with `<install-in-user-type>` configs rather than product-level hacks.
- **Treble, Linker & VNDK:** VNDK is deprecated—do not add `BOARD_VNDK_VERSION`,
  VNDK APEX references, or `ro.vndk.version` assumptions. Vendor native code must
  be self-contained or link only LL-NDK / stable AIDL interfaces. Diagnose
  missing `.so` / `dlopen` errors via `/linkerconfig/ld.config.txt` namespace
  boundaries, never by copying vendor libraries into `/system`.
- **16 KB page size:** Audit native ELFs and prebuilt blobs for 16 KB `LOAD`
  segment alignment (`llvm-readelf -l` / `readelf -l`, `p_align >= 0x4000` where
  required) and check `mmap` / physical page waste with `showmap` and `du` vs
  `du -b`.
- **VINTF & AIDL HALs:** AIDL HALs are default (integer `<version>`,
  `INTERFACE/INSTANCE` fqnames). `<hal optional="true">` is deprecated and
  unsupported in Android 16+ (per `source.android.com` VINTF compatibility matrix
  docs)—do not emit it. Verify effective manifests across `/vendor/etc/vintf/`,
  `/odm/etc/vintf/`, vendor APEX VINTF fragments, `lshal`, and `assemble_vintf`.
- **Kernel & Boot:** Target GKI (`android16-6.12` and `android17-6.18` per
  [Android 17 GKI releases](https://source.android.com/docs/core/architecture/kernel/android17-6.18-releases)).
  Enforce strict KMI compliance—never hack `debugfs`, KASAN, or UBSAN into
  production GKI builds. Package out-of-tree modules cleanly in `vendor_dlkm`,
  `odm_dlkm`, or `system_dlkm` (`modules.load*` / `modules.dep` ordering). Pass
  early parameters via `BOARD_BOOTCONFIG` (`/proc/bootconfig`) and target
  Generic Bootloader (GBL) / `fastbootd` dynamic partition layouts.

## 3. Integration, Build & Manifest Checks

### Device, HAL, and SELinux Integration
- **Make evaluation order:** Product config runs before `BoardConfig.mk`.
  Product-partition props override system props of the same key.
  `PRODUCT_*_PROPERTIES` values cannot contain spaces; `PRODUCT_COPY_FILES`
  keeps the first rule for a destination.
- **Prebuilt blobs & shims:** Pair HAL/driver blobs with one consistent firmware
  build. Soong `shared_libs` on a prebuilt does not add `DT_NEEDED`; use
  extraction fixups (`--add-needed`) and verify with `readelf -d`. Diff
  `extract-files` regenerated makefiles in a scratch copy before overwriting
  manual edits.
- **Android 17 SELinux domains:** Apps targeting SDK <= 36 run in versioned
  domains (`priv_app_36`, `platform_app_36`) on Android 17; mirror required SoC
  `sepolicy_vndr` rules (`hal_client_domain`, `get_prop`) explicitly where
  needed. Isolated `extra_system_uid_app_domain(...)` helpers do not inherit
  `system_app` permissions.
- **Blast-radius check before removal or new code:** Trace `PRODUCT_PACKAGES`,
  Soong visibility/namespaces, init `.rc` triggers, SELinux types/contexts,
  VINTF fragments, `dlopen` consumers, and release-flag service moves before
  deleting entries or introducing new interfaces.

### Kernel & Device Trees
- **Module ABI:** Vermagic matching does not establish KMI compatibility; check
  symbol CRCs, exported KMI lists, and module signing config.
- **DTBs:** Prebuilt `.dtb` files often concatenate multiple FDT blobs (`dtc`
  reads only the first). Split on FDT magic and match `model`/`compatible`.

### Build & Manifest Verification
- Use the tree's own build entrypoint (`envsetup.sh`), read `BUILD_ID` and
  `TARGET_RELEASE` directly, and watch for unpulled Git LFS pointers after
  `repo sync`.
- Check edit timestamps against `out/soong/soong.*.variables` and ninja files.
  Treat a fresh artifact mtime and plausible size—not just wrapper exit code—as
  build completion; `out/error.log` is also empty when a build was stopped.
  A shell that wraps `grep` breaks `lunch`: `unset -f grep egrep fgrep` first. Use
  `m <module>` as a fast gate; `selinux_policy` also runs contexts tests a product
  build may skip (see
  [build-and-release-verification.md](build-and-release-verification.md)).
- Compare APK signer digests against generated `mac_permissions.xml` when apps
  fail with `seinfo=default`.
- Inspect `.repo/manifest.xml`, local manifests, and `repo manifest -r`. Replay
  commits onto remote tips instead of forcing detached snapshots, and publish
  cross-repo dependencies in dependency order before updating manifest pins.
