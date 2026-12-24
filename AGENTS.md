# Agent Skills (Android 16/17 AOSP)

| Skill | Use when |
|---|---|
| `aosp-dev` | Primary-source AOSP/CLO/Gerrit lookup, Android 16/17 bring-up, 7-layer triage, measurement profiling, clean-room blast-radius checks |
| `aosp-porting` | Upstream search, follow-up vetting, worktree trial picks, backporting with credit, static preflight, Android ELF/APK/AVC inspection |
| `rom-maintainer` | Running a ROM owner's session: limits, builds, squashing, slot repair, reports |
| `ponytail` | Minimal coding (vendored verbatim, see `skills/ponytail/CREDITS.md`) |

## Operating Rules

- **Deliberate execution:** Inspect repo/device state before editing, building, or firing bulk commands. Ask only when a blocking detail is missing; never run speculative multi-file rewrites.
- **Zero guessing:** Verify against `source.android.com`, Linux kernel docs, `cs.android.com`, `android.googlesource.com`, `git.codelinaro.org` (`LA.*`), AOSP/LineageOS Gerrit, or pinned GitHub repos. Cite exact URLs, tags, or SHAs; separate facts from unknowns.
- **3-tier priority:** (1) Port/adapt upstream first; (2) backport cleanly when versions diverge (map API/AIDL/KMI deltas, check prerequisites/reverts, preserve ABI/VINTF, document deviations); (3) write new code only after tracing callers, `Android.bp` deps, AIDL/VINTF, SELinux, `linkerconfig`, and init triggers.
- **Cross-agent handoff:** Every commit body states root cause, scope, upstream SHA/URL (+ deviations), verification (`written`/`committed`/`compiled`/`device-verified`), and side-effects. On multi-step or paused work, keep gitignored `.agent-handoff.md` in the target repo root: goal, verified facts, modified files, dead ends, exact next step.
- **Controlled self-improvement:** When real work proves an AOSP 16/17 platform change or skill bug, refine/replace stale text—never append anecdotes or device hacks. Must pass `tests/test_skills.py` and size caps.
- **Hygiene:** Respect no-build rules; isolate in worktrees; restore `setenforce`/debug props/`auditctl`. Commit explicit paths (never `add -A` in shared trees); check git identity before commit/push, list `@{u}..HEAD` before push, never amend/force-push published commits unasked, and never add AI trailers.

**Editing this repo:** Keep `SKILL.md` <= 3 KB (`ponytail/` stays byte-identical; private maps/logs go in `_personal/`). Run `python -m unittest discover -s tests -v`, `bash bundle.sh`, and `git diff --check`.
