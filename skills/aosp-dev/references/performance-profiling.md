# Measurement-Only Performance Profiling

Diagnose frame drops, memory pressure, and background throttling exclusively
from measurements on the target device. This guide prescribes **no** speculative
sysctl knobs, `powerhint.json` values, LMKD constants, or SurfaceFlinger
properties.

## 1. Valid Measurement Conditions

A measurement is valid only when:
- Screen is on and unlocked, with debug overlays (e.g., HWUI bars) disabled.
- No background service is crash-looping or running initial `dexopt`.
- Baseline and candidate runs use the same harness, thermal state, and build
  configuration.
- Only one variable changes per measurement; restore all test state afterward.

## 2. Frame & Scheduler Tracing (`perfetto`)

1. Capture a bounded trace covering the exact jank/latency reproduction using
   `perfetto` (enable `sched`, `freq`, `idle`, `gfx`, `view`, `wm`, `am`, and
   `binder_driver` ftrace/atrace categories).
2. Query the trace with `trace_processor` (or Perfetto SQL) rather than
   eyeballing timelines:
   - Isolate whether frame misses originate on app UI/RenderThread, Binder IPC,
     `SurfaceFlinger`, or HWC/display fence waits.
   - Check CPU frequency/migration (`sched_waking`, `cpu_frequency`) and
     `binder_transaction` lock contention during missed deadlines.

## 3. App & Compositor Frame Timing (`gfxinfo`)

- Reset counters, run the scenario, and dump detailed frame histograms:
  ```sh
  adb -s SERIAL shell dumpsys gfxinfo <package> reset
  # run reproduction
  adb -s SERIAL shell dumpsys gfxinfo <package> framestats
  ```
- Inspect `Total frames rendered`, `Janky frames`, 90th/95th/99th percentiles,
  and per-stage breakdown (`Animation`, `Traversal`, `Draw`, `Sync`, `Issue`,
  `SwapBuffers`) to pinpoint CPU vs GPU vs vsync/composer stalls.

## 4. Cached Apps Freezer Diagnostics

- Inspect freezer state and freeze/unfreeze reasons via `dumpsys activity`:
  - Check `CachedAppsFreezer` configuration, freeze latencies, and processes
    blocked from freezing (e.g., active binder transactions, wakelocks,
    foreground services).
- Verify kernel cgroup v2 freezer state directly on device when needed:
  `/sys/fs/cgroup/.../cgroup.freeze` (`1` frozen, `0` unfrozen) and
  `cgroup.events` (`frozen`).

## 5. Memory, Page Cache & Refaults (cgroup v2 vs `meminfo`)

- `dumpsys meminfo` tracks process PSS/RSS and slab/ion totals, but misses
  unmapped file page cache and thrashing inside app/system cgroups.
- Read cgroup v2 counters under `/sys/fs/cgroup/` (`memory.current`,
  `memory.stat`, and `memory.pressure`):
  - Track `file`, `active_file`, `inactive_file`, `anon`, and `slab`.
  - Watch `workingset_refault_anon` and `workingset_refault_file` (plus PSI
    `some`/`full` stalls in `memory.pressure`) to detect real thrashing before
    adjusting memory policies.

## 6. 16 KB Page Size Memory Overhead (`showmap`)

- Compare real physical memory footprint vs logical file size on 16 KB builds:
  - Use `adb -s SERIAL shell showmap <pid>` to inspect per-mapping `PSS`,
    `Private Dirty`, `Private Clean`, and alignment padding across `.so` /
    `.apk` / `.odex` mappings.
  - Compare `du` (allocated blocks) vs `du -b` (apparent byte size) on
    extracted files and page-aligned artifacts.
