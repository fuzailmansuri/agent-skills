# Build & Release Verification

A build that exits 0 is not a verified build. Check the artifacts that will be
flashed, and check them where they are final.

## 1. Check the Right Artifact

- **Installed images, not intermediates:** `out/target/product/<dev>/obj/PACKAGING`
  and `target_files_intermediates` keep the packaging of the *previous* build
  until the next packaging step runs. Glob only the partition folders
  (`system`, `system_ext`, `product`, `vendor`, `odm`) when a check runs between
  a module build and packaging, or it will report the old files.
- **Signed package, not `out/`:** Release-signed builds differ from the unsigned
  tree. Read props and policy from the signed `target_files` zip
  (`unzip -p <zip> SYSTEM/build.prop`, `SYSTEM/etc/selinux/plat_sepolicy.cil`),
  and take `boot`, `init_boot`, `vendor_boot`, and `recovery` images from its
  `IMAGES/` folder so they match the OTA zip.
- **Publish hashes:** Record `sha256sum` of every file handed to a tester.

## 2. Dexpreopt Class-Loader Context

ART rejects a prebuilt `.odex` when the class-loader context compiled into it
differs from the one the app gets at runtime, and the app then runs slower
until it is recompiled on device. The order of shared libraries is part of the
context, and the build can pass with the order wrong.

- **Symptom:** One preopted app is slow after a clean flash and becomes smooth
  after `cmd package compile -m speed -f <pkg>`.
- **Compare three lists** for the app:
  1. Compiled: the `PCL[...]` string inside the installed `.odex`
     (`strings -n 20 <app>.odex | grep -m1 -o 'PCL\[[^ ]*'`).
  2. Build's view: `ClassLoaderContexts` in
     `out/soong/.intermediates/<path>/<module>/android_common/dexpreopt/<module>/dexpreopt.config`.
  3. Runtime: `<uses-library>` order in the merged manifest
     (`aapt2 dump xmltree --file AndroidManifest.xml <apk>`), required entries
     first as listed, optional ones only if the library is on the device.
- **Fix in the owning `Android.bp`:** List `uses_libs` / `optional_uses_libs`
  in the manifest's order. Libraries pulled in through `static_libs` manifests
  count too, so read the *merged* manifest, not the app's own.
- Apps compiled with the `verify` filter are affected less; check `speed` and
  `speed-profile` apps first.

## 3. SELinux Build Targets

- `m selinux_policy` builds more than a product build does: it also runs the
  `*_contexts_test` checks against the precompiled policy. A failure there may
  come from vendor `*_contexts` entries that were already stale. Before blaming
  a new rule, check whether the same target passed, or ever ran, in the last
  good full build log.
- To confirm a new rule shipped, grep the built CIL
  (`<partition>/etc/selinux/*.cil`) for the exact `allow` or `genfscon` line.
- `chown` / `chmod` in an init `.rc` needs `setattr` on the target's label for
  `init` (or `vendor_init`), in addition to any `open`/`read`/`write`.

## 4. Gating a Long Build

- Build the changed modules first (`m <modules>`), run the artifact checks
  above, and only then start the full build and packaging. A wrong check costs
  minutes instead of the whole build.
- Make every gate fail loudly: propagate exit codes, and prove the gate can
  fail by running it once against a known-bad artifact.
- Do not edit a tree while it builds. Prepare commits in a scratch clone or
  `git worktree`, and apply them after the build ends.
- When a gate fails, find out whether the product or the gate is wrong before
  changing either.
