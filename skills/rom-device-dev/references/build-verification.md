# Builds, signing and what a build contains

## Before building

- A no-build instruction covers module compiles and "quick checks" too; use static
  review and say what stays untested.
- Use the tree's own entrypoint (`vendor/<rom>/build/envsetup.sh`, scripts at the
  tree root). Commands from another ROM family (`breakfast`, `mka bacon`) may not exist.
- Read `BUILD_ID` and `TARGET_RELEASE` from the build; notes go stale.
- After `repo sync`, look for Git LFS pointer files (small text files starting with
  `version https://git-lfs`) in place of images or APKs; run `git lfs pull` there.
- One `out/` per build. Detect running builds by exact process name
  (`pgrep -u "$(id -u)" -x 'soong_ui|ninja|soong_build' -l`); `pgrep -f` and
  `pkill -f` can match their own command line.

## What a build contains

- Product config is read when the build starts; later edits are not in it. Compare edit
  times with `out/soong/soong.*.variables` and the ninja file mtimes, and tell the user
  which edits a given zip contains.
- A wrapper's exit status is not success. Success is a new artifact with a fresh mtime
  and plausible size. Some failures appear only at target-files/OTA generation (VINTF
  assembly, partition size); check partition budgets before packing.
- A kill with no compiler error (exit 137) on a shared host is usually memory or load.
  Check OOM logs and load, then retry with a bounded `-j`.
- Faster gates: `m <module>` (add `selinux_policy` for policy and neverallow checks)
  before a full build. If Soong cannot run, a module's compile commands can be taken
  from the existing ninja graph; report that as a partial check.

## Signing

- Generate release keys with `development/tools/make_key` into a private, ignored
  directory. Do not invent certificate subject fields; ask. Confirm the key path the
  build actually includes. Never push private keys to any remote. Changing keys needs
  a clean flash.
- An app dying in `selinux_android_setcontext` with `seinfo=default` usually means its
  signer does not match the generated `mac_permissions.xml`, not a missing allow rule.
  Compare the APK signer digest with that file; an app-local `certificate:` keeps the
  AOSP signer, and shared-UID apps must agree.
- For a test-key OTA from a finished build, run `ota_from_target_files -k
  build/make/target/product/security/testkey` on the existing target-files zip rather
  than a release-signing wrapper that expects a release key layout.

To confirm what the device is actually running, see `first-boot-debugging.md`.
