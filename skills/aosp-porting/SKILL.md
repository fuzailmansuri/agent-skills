---
name: aosp-porting
description: >-
  Search upstream AOSP, CodeLinaro, LineageOS Gerrit, and maintainer repos;
  vet, trial, cherry-pick, or backport commits with full credit; audit Android
  blobs, HALs, APKs, and SELinux AVCs; and run static preflight or history repair.
---

# AOSP Porting, Backporting & Android RE

Search upstream first, vet follow-ups and target dependencies, trial in a
worktree, preserve upstream credit, and document deviations and verification.

## Workflow

1. **Search upstream:** Query local trees, `cs.android.com`,
   `android.googlesource.com`, `git.codelinaro.org` (`LA.*`), AOSP/LineageOS
   Gerrit, and GitHub. Pin exact SHAs/URLs.
2. **Vet:** Run `followups.py`, then confirm every symbol, `Android.bp` dep,
   AIDL version, SELinux type, and init trigger in the target.
3. **Trial:** Test with `fetch-patch.py --check` or `upstream-diff.sh` in a
   throwaway worktree.
4. **Port or backport:** Keep straight picks with `git cherry-pick -x`. Across
   divergent bases (e.g., Android 17 -> 16), map API/AIDL/KMI deltas, preserve
   ABI/VINTF contracts, and document deviations.
5. **Verify:** Run `preflight.py` (state its limits) or inspect ELF/APK/AVC
   artifacts directly.
6. **Handoff:** Record root cause, scope, upstream SHA/URL + deviations,
   verification state, and side-effects in the commit body (plus
   `.agent-handoff.md` on multi-step/paused work).

## Scripts (`scripts/`)

Run from this skill's folder; pass `-h` for flags (`python` / `bash`).

| Script | Purpose |
|---|---|
| `fetch-patch.py` | Fetch mbox patches; filter/map paths; `--check` / `--am` |
| `followups.py` | Search GitHub for post-commit `REVERT`/`MENTION`/`FIX`/`TOUCH` |
| `upstream-diff.sh` | Cumulative worktree trial picks (`HAVE` / `CLEAN` / `CONFLICT`) |
| `hunk-coverage.py` | Added-line overlap between a bulk commit and candidate patches |
| `fold-commits.py` | Fold fixes into earlier commits without touching files |
| `credit.py` | Format author, source URLs, and trailers from upstream metadata |
| `preflight.py` | Heuristic `lists`, `vendor`, `sepolicy`, `vintf`, `init`, `modules` |
| `blob-intel.py` | Stdlib ELF deps, symbols, hints, strings, and dump cross-refs |
| `avc2rules.py` | Group SELinux AVCs; flag label-first and neverallow risks |
| `blob-drops.sh` | Net additions/removals across `proprietary-files.txt` revisions |
| `vendor-tree-diff.py` | Compare two GitHub vendor trees without cloning |
| `vendor-api-commit.py` | Dry-run and fast-forward GitHub vendor module/file commits |

## References

| Topic | Read |
|---|---|
| Host recipes, vetting, backporting protocol, credit, history surgery, static limits | [upstream-and-backporting.md](references/upstream-and-backporting.md) |
| ELF/16KB/namespace audits, HAL/init tracing, APK/DEX, AVC triage, Git pitfalls | [android-re.md](references/android-re.md) |
