# Android Reverse Engineering & Pitfalls

Pin the target firmware build, partition, path, and SHA-256 before drawing
conclusions. Distinguish **observed** binary/log facts from **inferences** and
**unknowns**; a string or `DT_NEEDED` entry is a lead, not proof of execution.

## 1. Native ELF & Shared Library Audits

1. **Dependencies, exports & behavior hints:**
   - Run `python scripts/blob-intel.py FILE [--symbols] [--strings]` (or
     `--dir DIR --who-needs LIB --missing --orphans` across an extracted dump).
   - Use `llvm-readelf -d` / `readelf -d` and `llvm-objdump` when available to
     inspect `DT_NEEDED`, `SONAME`, `RUNPATH`, and dynamic symbols.
2. **16 KB page alignment:** Inspect `LOAD` segments with `llvm-readelf -l` /
   `readelf -l` (`p_align`) on vendor/system binaries and prebuilt APKs' native
   `.so`s when auditing Android 16/17 compatibility.
3. **Linker namespaces (no VNDK):** Verify cross-partition `dlopen` and
   `DT_NEEDED` legality against `/linkerconfig/ld.config.txt` and LL-NDK /
   stable AIDL boundaries. Do not assume `--orphans` means dead code—HAL
   loaders (`dlopen`), VINTF manifests, or framework JNI may load `.so`s
   dynamically.
4. **"Present" is not "fed":** A shipped daemon with init/SELinux entries can
   still sit idle if the stock framework set its trigger properties, sockets,
   or binder inputs. Find the actual writer in the stock dump before replacing
   or keeping a blob.

## 2. Vendor HAL, Binder & Init Service Tracing

- Trace every service end-to-end: `Android.bp` (`init_rc`, `vintf_fragments`) ->
  install partition -> `.rc` triggers (`on property:...`, `class`, `user`,
  `group`) -> executable SELinux label/domain -> `AServiceManager_addService` /
  `registerAsService` -> VINTF declaration (`/vendor/etc/vintf/` or vendor APEX
  fragment) -> framework/app client.
- When dropping a blob, check its `.rc` file for unrelated `on boot` /
  `on property` triggers needed by other services.
- For kernel nodes (`ioctl` / `sysfs` / `/dev/`), map the node to its owning
  kernel driver and verify payload structs and DAC/SELinux permissions.

## 3. APK, DEX & Manifest Inspection

- Inspect manifests, permissions, and compiled XML with `apkanalyzer` or
  `aapt2 dump xmltree --file ...` / `aapt2 dump resources` (useful when older
  `apktool` versions fail on newer resource tables).
- Decompile DEX with `jadx` when available (remember decompiled output is a
  reconstruction—verify suspicious constructs in smali/DEX strings).
- Check `privapp-permissions` XMLs, `sysconfig` (`sku_<name>`), and
  `mac_permissions.xml` signer matching alongside the APK.

## 4. SELinux AVC Triage (`avc2rules.py`)

- Run `python scripts/avc2rules.py LOG [--domain D] [--no-apps] [--te]` to
  group denials by `(scontext, tcontext, tclass)`.
- **Label before allowing:** If `avc2rules.py` prints `LABEL FIRST` (e.g.,
  `sysfs`, `proc`, `device`, `default_prop`, `vendor_file`), add a narrow
  `genfscon`, `file_contexts`, `property_contexts`, or `service_contexts` rule
  instead of granting access to a generic type.
- **Reject risky grants:** Never add `neverallow`-prone permissions (`execmem`,
  `sys_module`, `dac_override`), broad app-domain grants, or negation sets
  (`{ domain -untrusted_app }`).
- Verify under **enforcing** mode (`permissive=1` logs drop cascading denials),
  and validate candidates against platform `sepolicy` macros and `selinux_policy`.

## 5. Practical Git, API & Script Pitfalls

- **`git am -3` on shallow clones:** Fails when preimage blobs are absent; fall
  back to plain `git am` or `git apply --reject` and preserve authorship.
- **GitHub search & cross-fork compare:** `gh search code` covers default
  branches only; cross-fork compare returns 404 outside one fork network—check
  `gh repo view --json parent` or use `vendor-tree-diff.py`.
- **`proprietary-files.txt` diffs:** Section regeneration reorders lines; use
  `blob-drops.sh` instead of raw `git diff`.
- **Quoted paths in `fetch-patch.py`:** `--map`/`--include` intentionally exit
  on quoted paths (`diff --git "a/..."`) rather than mis-rewriting them.
- **Scripted file edits:** Never do `open(p, 'w').write(open(p).read())` (the
  `'w'` truncates first). Assert replacement counts and inspect `git diff --stat`.
- **Partial clones & detached worktrees:** Do not run `git am`/history surgery
  in broken shallow promisor scratch clones; `git worktree add -b X PATH`
  creates branch `X` even if `PATH` creation fails.
