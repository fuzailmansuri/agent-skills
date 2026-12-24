# Deterministic 7-Layer Debugging Triage

Follow this order so lower-layer failures are ruled out before chasing upper-layer
symptoms. Capture evidence before clearing buffers or rebooting, pass
`adb -s SERIAL` when multiple devices exist, and note that an unprivileged
`adb shell` on `user` builds proves nothing when reads fail silently.

## Pre-Triage: Confirm What Is Running

1. Verify the device actually runs your change: compare `ro.build.date` and
   hashes of the built artifact in `out/` against the pulled device file.
2. Snapshot baseline state before testing:
   ```sh
   adb -s SERIAL logcat -b all -d -v threadtime > logcat-before.txt
   adb -s SERIAL shell getprop > properties.txt
   adb -s SERIAL shell dmesg > kernel-before.txt
   ```

## Layer 1 — Bootloader / GBL / Bootconfig / Cmdline

- Check `/proc/bootconfig` (`BOARD_BOOTCONFIG` params) and `/proc/cmdline` for
  slot (`androidboot.slot_suffix`), verified boot state, hardware SKU, and
  console/ramoops parameters.
- Verify GBL / `fastbootd` dynamic partition mapping and `super` slot sizing if
  early mounts fail before `init` second stage.

- For an empty or unbootable slot, follow [slot-recovery.md](slot-recovery.md).

## Layer 2 — Early Crash Capture (`pstore` / `dmesg`)

- Inspect `/sys/fs/pstore/console-ramoops*` and `/sys/fs/pstore/pmsg-ramoops*`
  after unexpected reboots or kernel panics.
- Read `dmesg` for probe failures, `-EPROBE_DEFER` loops, regulator/clock
  errors, and early `init` parser errors before userspace services start.

## Layer 3 — Dynamic Partitions, `dlkm` Modules & Linker Namespaces

- Confirm `vendor_dlkm`, `odm_dlkm`, and `system_dlkm` mounted and check
  `lsmod` / `dmesg` for unknown symbols, KMI CRC mismatches, or signature
  rejections.
- For missing `.so` or `dlopen` failures, inspect `/linkerconfig/ld.config.txt`
  and process namespace boundaries (`adb shell cat /proc/<pid>/maps`), not just
  file presence. Verify 16 KB `LOAD` alignment (`llvm-readelf -l`) on prebuilts.
- Check `/proc/<pid>/fd` for open descriptors (`openfiles` does not exist).

## Layer 4 — VINTF & HAL Registration

- Run `lshal` (HIDL) and `dumpsys -l` / `service list` (AIDL) to confirm the
  HAL service actually registered its declared `INTERFACE/INSTANCE`.
- Inspect effective VINTF manifests across `/vendor/etc/vintf/`,
  `/odm/etc/vintf/`, and mounted vendor APEX VINTF fragments; validate merges
  with `assemble_vintf` (remember `<hal optional="true">` is unsupported in 16+).
- Check `init` `.rc` service state (`getprop | grep init.svc.`) for restarting
  or disabled services.
- When a setting has no effect, compare what the framework requested with what
  the HAL did (`dumpsys vibrator_manager`, `dumpsys media.audio_policy`, ...)
  before changing overlays: a HAL may map a whole input range to one output.

## Layer 5 — SELinux (Enforcing-First)

- **Test under enforcing** (`user` / enforcing `userdebug`). Permissive mode
  hides cascading denials and drops logs under audit rate limits.
- Temporarily disable audit rate limiting during capture only:
  `adb shell su 0 auditctl -r 0` (restore afterward).
- Audit domains and rules with `sepolicy-analyze <policy> permissive` and `-p`
  before assuming policy is clean.
- **Label before allowing:** Fix `file_contexts`, `genfs_contexts`,
  `property_contexts` (exact match vs prefix), or `service_contexts` before
  adding `allow` rules onto generic types (`sysfs`, `proc`, `device`,
  `vendor_file`, `default_prop`).
- **Ban negation rules** such as `{ domain -untrusted_app }`—they widen
  unexpected domains and trip neverallow checks.
- Treat `audit2allow` and `avc2rules.py` output as triage signal only, never as
  validated policy.

## Layer 6 — Native Crashes (`debuggerd` Tombstones)

- Read `/data/tombstones/tombstone_*` directly (header, `signal`, `code`,
  `fault addr`, `Abort message`, backtrace, and `memory map`) before scanning
  `logcat`.
- Triage specific runtime aborts immediately:
  - `__stack_chk_fail` / `FORTIFY`: stack buffer overflow or bounds violation.
  - `fdsan_error`: double-close or unowned file descriptor close.
  - `SYS_SECCOMP` (`SIGSYS`): missing syscall in the service's
    `seccomp_policy/*.policy`—add the required syscall, do not disable seccomp.

## Layer 7 — Live Framework State (`dumpsys` First)

- Query targeted `dumpsys` state instead of grepping unfiltered `logcat`:
  - `dumpsys activity` (processes, ANRs, broadcasts, freezer state)
  - `dumpsys window` / `dumpsys SurfaceFlinger` (layers, display modes, HWC)
  - `dumpsys jobscheduler` (pending/blocked jobs, constraints)
  - `dumpsys meminfo` / `dumpsys gfxinfo <pkg> framestats`
- Also verify live `aconfig` flag state with `aflags list` so fixes are not
  applied to inactive code paths.
- One preopted app slow after a clean flash: suspect a rejected `.odex` (see
  [build-and-release-verification.md](build-and-release-verification.md)).

- Never cut a `dumpsys` short with `head` or `grep -q`: a service that does not
  handle SIGPIPE dies with it. Write it to a file on the host, then search that.

## Cleanup

Restore every temporary test mutation (`setenforce`, debug properties,
`auditctl -r`, pushed `/data/local/tmp` binaries, mounts) and report any crashes
your experiments triggered.
