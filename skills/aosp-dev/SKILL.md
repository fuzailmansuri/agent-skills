---
name: aosp-dev
description: >-
  Develop, debug, and profile Android 16 and Android 17 AOSP trees, device
  integration, HALs, VINTF, SELinux, and GKI kernels. Use for primary-source
  AOSP/CLO/Gerrit research, device bring-up, layered boot/runtime triage,
  measurement-based profiling, or clean-room engineering with blast-radius checks.
---

# AOSP 16/17 Development & Triage

Verify against primary sources first, change the smallest owning layer, and
prove behavior with explicit build or runtime evidence. For upstream patching,
backporting, or binary/APK inspection, use the `aosp-porting` skill.

## Rules

1. **Read primary sources first:** Ground every symbol, flag, property, and
   contract in `source.android.com`, Linux kernel docs, `cs.android.com`,
   `android.googlesource.com`, `git.codelinaro.org` (`LA.*`), AOSP/LineageOS
   Gerrit, or pinned maintainer commits. Separate observed facts from unknowns.
2. **Android 16/17 baseline only:** Use Soong (`Android.bp`) and `aconfig`
   flags (`Android.mk` is migration debt). Assume VNDK is deprecated (use
   LL-NDK / stable AIDL and `linkerconfig` namespaces), AIDL HALs are default
   (no `<hal optional="true">` in 16+), 16 KB ELF alignment applies, and
   GKI (`android16-6.12`, `android17-6.18`) KMI rules are strict.
3. **Follow the 3-tier priority:** Port upstream first, backport cleanly when
   versions diverge, and write new code only when no upstream fix fits.
4. **Blast-radius check before writing new code:** Trace all callers,
   `Android.bp` dependencies, AIDL/VINTF contracts, SELinux domains,
   `linkerconfig` namespaces, and init triggers before editing.
5. **Respect constraints and restore state:** Honor no-build instructions,
   work in isolated git worktrees when needed, and restore temporary device
   state (`setenforce`, debug props, `auditctl`) after testing.

## Reference Guides

| Task | Read |
|---|---|
| Upstream lookup, AOSP 16/17 tree map, Soong/VINTF/GKI/16KB invariants, build & manifest checks | [research-and-architecture.md](references/research-and-architecture.md) |
| Deterministic 7-layer boot, HAL, SELinux, tombstone, and framework triage | [debugging-triage.md](references/debugging-triage.md) |
| Empty or broken slots, wiping, sideload, bootloader locking | [slot-recovery.md](references/slot-recovery.md) |
| Measurement-only profiling (`perfetto`, `gfxinfo`, freezer, cgroup v2, `showmap`) | [performance-profiling.md](references/performance-profiling.md) |
| Artifact checks before release: dexpreopt context, signed package, SELinux targets, build gates | [build-and-release-verification.md](references/build-and-release-verification.md) |
