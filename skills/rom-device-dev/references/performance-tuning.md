# Performance, memory and power tuning

Prefer established AOSP and Android Common Kernel (ACK) mechanisms over vendor hacks
or copied property blocks. Measure frame pacing, PSI/swap pressure, thermals, and
regressions on the target hardware before keeping any change.

## 0. Diagnose before tuning

- For a smoothness complaint, trace one frame from touch to panel (input boost, hint
  session, power HAL, scheduler, SurfaceFlinger, GPU, composer, panel mode) before
  diffing components one at a time. Boost logic is a common culprit; for example, easy
  frames must not drive a load boost below baseline.
- A measurement is valid only with the screen on and unlocked, debug overlays such as
  profile-HWUI off, no crash-looping services, and the same harness before and after.
  Retract a "root cause" the numbers do not support.
- Work within the user's constraints (make blur cheaper rather than disabling it).
  When the user names a smooth reference build, diff it first, release config included.
- Review third-party "smoothness" commits as code, not by title. Do not copy global
  compiler flags from another ROM without measurements; they rebuild everything and
  can break toolchains.
- Check that precompiled code reaches the device: `BOARD_USES_SYSTEM_OTHER_ODEX`
  places odex on `system_other`, which OTAs do not carry. Inspect target-files and
  `dumpsys package dexopt`. Precompile selectively; image size is a real cost, and
  prebuilt apps need correct `uses_libs` to be compiled.
- Batch measurements and change one variable at a time; restore all state afterwards.

## 1. Upstream contracts over OEM hooks and duplicate props

- **Cgroups / task placement:** Replace deprecated `writepid /dev/cpuset/... /dev/stune/...`
  entries in `.rc` service definitions with AOSP `task_profiles` (e.g.,
  `ProcessCapacityHigh`, `CameraServiceCapacity`, `HighPerformance`) backed by the
  target's `task_profiles.json`.
- **FUSE passthrough vs OEM shortcircuit patches:** On ACK kernels with
  `persist.sys.fuse.passthrough.enable=true`, drop conflicting OEM FUSE shortcircuit or
  scheduler-boost hooks instead of carrying both.
- **Dalvik / ART properties:** Inherit the appropriate AOSP heap makefile (such as
  `phone-xhdpi-6144-dalvik-heap.mk`) and set `dalvik.vm.dex2oat64.enabled=true` cleanly;
  remove duplicate `dalvik.vm.heap*` overrides from `vendor.prop` when already
  inherited from the product/framework layer.
- **PinnerService (`config_defaultPinnerServiceFiles`):** Audit pinned paths against the
  actual build outputs on target (`framework.jar`, `services.jar`, `updatable-media.jar`,
  `libhwui.so`, active GPU/SDM libraries) and remove dead vendor `.oat` entries not built
  on AOSP.
- **RRO overlay partition order:** When vendor/ODM display or color-mode overlays must
  override QSSI `/product` overlays, provide an explicit `/product/overlay/partition_order.xml`
  (`system < system_ext < product < vendor < odm`) rather than relying on AOSP's default
  precedence.
- **CLO `perfconfigstore.xml` & PowerHAL ownership:** CLO-only feature toggles (such as
  SilkyScrolls or learning-module overrides) in `perfconfigstore.xml` can suppress standard
  AOSP/QCOM Power AIDL interaction and launch boosts; strip unsupported CLO overrides or
  remove the legacy QTI `perfd` / `iop` stack when running `power-libperfmgr` or an OSS
  PowerHAL. When adopting `power-libperfmgr`, wire `powerhint.json` nodes (CPU min/max,
  KGSL powerlevels/`idle_timer`, `bw_hwmon`, `devfreq-l3`, `/dev/cpu_dma_latency`, UFS
  `clkgate_enable`, `sde-crtc-0/early_wakeup`, `DOUBLE_TAP_TO_WAKE`, thermal `dex2oat`
  caps), matching SELinux (`proc_sched`, `vendor_powerhal_prop`), and
  `vendor.powerhal.init=1` on boot complete.
- **Cross-partition property hygiene:** Keep `system.prop` and `vendor.prop` consistent
  across major Android upgrades so stale bring-up flags (e.g., `persist.sys.force_sw_gles`,
  outdated `ro.gfx.driver.*`, or conflicting `debug.stagefright.ccodec` versions) do not
  remain alongside current `vendor.prop` settings.
- **Scheduler / driver ABI alignment:** Match `kernel/sched/walt` (or EAS) and
  coupled drivers (`ufs`, `bwmon`, `devfreq`) to the same platform generation; revert
  incompatible out-of-tree boost hooks rather than leaving mismatched stubs.

## 2. Graphics, SurfaceFlinger and display

- **Vulkan UI & ANGLE:** Enabling `TARGET_USES_VULKAN := true` or shipping `ANGLE` can
  eliminate UI frame skips on supported GPUs, but verify Vulkan driver stability across
  apps and CTS/VTS before defaulting it on. Drop redundant vendor ANGLE flags when ANGLE
  is already shipped in `/system`, and remove stub updatable GPU driver properties/APKs if
  no driver implementation exists.
- **Background blur & compositor bloat:** `ro.surface_flinger.supports_background_blur=0`
  reduces GPU and compositor bandwidth pressure on mid-range GPUs; keep it `1` only where
  frame-time headroom and power budget support it. Remove unnecessary OEM shader pre-warm
  daemons (such as `occe_create`) when unused.
- **Phase durations, idle timers & UI toggles:** On modern SurfaceFlinger targets, verify
  `debug.sf.use_phase_offsets_as_durations=1`, `debug.sf.enable_gl_backpressure=1`,
  `vendor.gralloc.disable_ubwc=0`, and panel-matched `set_idle_timer_ms` /
  `set_touch_timer_ms` values against actual panel refresh behavior. Only expose
  minimum-refresh-rate UI switches when HWC actually implements them, and set
  `config_dozeAfterScreenOffByDefault=true` where doze must wait for screen-off transitions.
- **Display cpuset isolation:** Only pin `/dev/cpuset/display/cpus` or `audio-app` /
  `camera-daemon` masks when backed by trace evidence on that exact core topology.

## 3. Memory, ZRAM, LMKD, ART and storage

- **ART GC:** Enable `PRODUCT_ENABLE_UFFD_GC := true` when the target kernel supports
  userfaultfd (`CONFIG_USERFAULTFD` and matching GKI/kernel capability).
- **ZRAM and writeback:** Trace the single owner configuring zram (`fstab.zram*` vs
  `init.qcom.post_boot.sh` / `init.kernel.post_boot.sh`, ensuring the script's skip prop
  such as `ro.vendor.zram.swapon` matches the fstab property). Use `lz4` (or measured
  algorithm), `vm/page-cluster=0` for low-latency single-page swap, disable
  `zs_handle`/`zspage` `store_user` tracking if present, and evaluate
  `zram_backingdev_size` writeback on flash wear vs memory retention.
- **LMKD:** Tune `ro.lmk.kill_heaviest_task`, `ro.lmk.kill_timeout_ms`, and
  `ro.lmk.swap_free_low_percentage` from PSI and app-relaunch telemetry rather than
  blindly copying values across RAM tiers.
- **Read-only partitions & Virtual A/B:** EROFS (`BOARD_*IMAGE_FILE_SYSTEM_TYPE := erofs`)
  reduces image footprint and can improve read locality; verify kernel `CONFIG_EROFS_FS`,
  drop ext4 mount flags (`barrier=1,discard`) and ext4 reserved-size includes
  (`BoardConfigReservedSize.mk`), align AVB/OTA postinstall `FILESYSTEM_TYPE_*`, and
  verify `ro.virtual_ab.compression.threads` / `merge_delay_seconds` behavior on target.

## 4. Kernel config layering, boot speed and hardening

- **Layered config fragments:** Compose `gki_defconfig` + SoC perf config + a minimal
  device fragment (keeping device-specific peripheral drivers modular `=m` where GKI
  requires it) rather than maintaining a forked monolithic defconfig. On older QCOM
  targets, prefer replacing bloated shell post-boot scripts with a concise declarative
  `init.power.rc` once node ownership is audited.
- **Parallel module loading & boot-time I/O staging:** `androidboot.load_modules_parallel=true`
  in `BOARD_BOOTCONFIG` speeds up first-stage ramdisk module init when module ordering and
  dependencies in `modules.load*` are clean. Disabling UFS `clkscale_enable` with elevated
  `dm-*` `read_ahead_kb` during early boot—then re-enabling clock scaling, lowering
  `read_ahead_kb` (e.g., `512`), and running `lmkd.reinit` on `sys.boot_completed=1`—avoids
  throttling critical boot I/O while bounding steady-state read-ahead. Also avoid duplicate
  `swapon_all` triggers across `fstab.zram` and `fstab.${ro.boot.hardware}`.
- **Uclamp / `dex2oat` / devfreq / IRQs:** Where `vendor_sched` or `cpuctl` exposes
  `uclamp_min` and `dex2oat` group knobs, keep foreground/top-app above little-core
  saturation only as measured, and bound background `dex2oat` ramp-up to prevent
  thermal/battery spikes. On QCOM devfreq targets, verify `mem_latency` (`ratio_ceil`,
  `polling_interval`, `wb_filter_ratio`/`wb_pct_thres`) and `compute` governors, and
  when display/GPU IRQs are pinned manually, exclude them cleanly via
  `msm_irqbalance.conf` `IGNORED_IRQ` (repeatable via `extract-files.py` `blob_fixup`)
  only when backed by frame-jitter/affinity traces.
- **Compiler, runtime hardening & `pstore`:** Prefer fixing Clang `-Werror` warnings, CFI
  indirect-call callback signatures (e.g., `KOBJ_ATTR` callbacks matching `kobj_attribute`),
  and deprecated kernel APIs (`xa_is_value`, `mmap_lock`, `wakeup_source`) while keeping
  `LTO_CLANG`, `CFI_CLANG`, and `SHADOW_CALL_STACK` enabled. Configure
  `pstore`/`ramoops` for crash logs, and check whether cmdline flags like
  `qcom_dload_mode.download_mode=0` block firmware-assisted `pstore` capture on reset.

## 5. Logging, daemons and Wi-Fi hygiene

- Gate speaker-calibration/ETM diagnostic packages to `eng` instead of `userdebug` when
  they add runtime overhead, restrict unintended modem logging init triggers via SELinux
  property rules, and dial back noisy vendor runtime/NFC/audio debug logs
  (`NFC_DEBUG_ENABLED=0`, `STNFC_FW_DEBUG_ENABLED=0`, `AUDIO_FEATURE_ENABLED_DYNAMIC_LOG=false`).
- Remove legacy OEM background daemons, unused QTI perf/telemetry stacks
  (`poweropt-service`, `qspmsvc`, `iop@2.0`, `servicetracker`, `liblearningmodule`,
  `libprekill`, `irsc_util`, `ATFWD`), duplicate daemon triggers (such as disabling
  `xtra-daemon` in `izat.conf` when `init` already manages it), and unbacked VINTF
  entries (e.g., vendor `software` Codec2 when provided by system) only after verifying
  no active HAL or property consumer depends on them.
- In boot-time `/proc` or `/sys` tuning scripts (such as `/proc/irq/<n>/smp_affinity`),
  `stat` the target node first (`[ -f ... ] && echo ...`) so an uncached dentry does not
  cause shell `O_CREAT` to check write on a `0555` parent directory and trigger
  `dac_override`. For dynamic hypervisor sysfs wakeup paths, wildcard the unit address in
  `file_contexts` instead of hardcoding boot addresses in `genfs_contexts` so
  `SuspendSepolicyTests` passes across reboots.
- When vendor services hit `libminijail` syscall denials, add only the required syscall
  to the matching `seccomp_policy/*.policy` rather than disabling seccomp; keep
  `check_elf_files` enabled on prebuilt vendor libraries once dependencies resolve, and
  watch for C++ object-size ABI drift (e.g., `ComponentStore`/`RefBase`) when pairing
  older vendor Codec2/HAL binaries with newer AOSP shared libraries.
- On QCOM `WCNSS_qcom_cfg.ini` and framework Wi-Fi overlays, validate Adaptive 11R roaming,
  neighbor RSSI thresholds (`gNeighborLookupThreshold` and
  `config_wifi_framework_wifi_score_*_rssi_threshold_*`), modulated DTIM (`gEnableModulatedDTIM`),
  NUD tracking (`gEnableNUDTracking`), runtime PM (`gRuntimePM`), and MCC-to-SCC behavior
  against actual AP roaming and suspend/resume stability rather than applying blanket Wi-Fi
  tweaks.
- For smooth 60 fps boot animation without main-thread decode hitching, pair
  `AImageDecoder` cleanup (`AImageDecoder_delete`), asynchronous next-frame decode prefetch,
  monotonic frame-deadline pacing, explicit `ANativeWindow_setFrameRate`, EGL high-priority
  context selection (when `EGL_IMG_context_priority` is present), and `top-app`/urgent
  priority while bounding early-boot background cpusets (`0-3`) in `early-boot`.
