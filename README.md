# agent-skills

Lean, source-backed Android 16 and Android 17 AOSP engineering skills for AI
coding agents. Personal device maps and sync logs belong in `_personal/`
(gitignored, never pushed).

| Skill | What it covers | Credit |
|---|---|---|
| [`aosp-dev`](skills/aosp-dev/SKILL.md) | Primary-source AOSP/CLO/Gerrit research, Android 16/17 bring-up, 7-layer debugging triage, measurement-only profiling, blast-radius checks | original work, this repo's author |
| [`aosp-porting`](skills/aosp-porting/SKILL.md) | Upstream search, follow-up vetting, worktree trial picks, structured backporting with credit, static preflight, Android ELF/APK/AVC inspection | original work, this repo's author |
| [`rom-maintainer`](skills/rom-maintainer/SKILL.md) | How to run a maintainer's session: permission limits, builds in progress, pasted errors, squashing, honest reports | original work, this repo's author |
| [`ponytail`](skills/ponytail/SKILL.md) | **Verbatim copy of the core skill of [Ponytail](https://github.com/DietrichGebert/ponytail)** (MIT): the smallest change that fully solves the task | **FULL credit to [Ponytail](https://github.com/DietrichGebert/ponytail) and its author** — see [`CREDITS.md`](skills/ponytail/CREDITS.md) |

## Android 16 & Android 17 Baseline

- **Build & config:** Soong (`Android.bp`) and `aconfig` flags (`Android.mk` is migration debt); SKU filtering via `/product/etc/sysconfig/sku_<name>/` (`install-in-user-type`).
- **Treble, Linker & VNDK:** VNDK is deprecated; vendor libraries must be self-contained or use LL-NDK / stable AIDL, verified via `system/linkerconfig` namespaces.
- **16 KB page size:** Audit ELF `LOAD` segment alignment (`llvm-readelf -l`) and page-size overhead (`showmap`, `du` vs `du -b`).
- **VINTF & AIDL HALs:** AIDL HALs are default; `<hal optional="true">` is unsupported in Android 16+. Verify with `lshal`, `/vendor/etc/vintf/`, APEX fragments, and `assemble_vintf`.
- **Kernel & boot:** GKI (`android16-6.12`, `android17-6.18`), strict KMI, `vendor_dlkm`/`odm_dlkm`/`system_dlkm`, `BOARD_BOOTCONFIG` (`/proc/bootconfig`), and GBL / `fastbootd` dynamic partitions.

## Cross-Agent Handoff

Any agent (Claude Code, Codex, Gemini CLI, Antigravity) should be able to resume
work cold:

- **Commit body template:**
  - Root cause and exact scope of the change
  - Upstream SHA/URL (if ported or backported, plus exact adaptations/deviations)
  - Verification state: `written` / `committed` / `compiled` / `device-verified`
  - Known side-effects or remaining gaps
- **Multi-step / paused tasks:** Maintain gitignored `.agent-handoff.md` in the
  target repo root with: **goal**, **verified facts** (file paths, SHAs, URLs),
  **modified files**, **dead ends already ruled out**, and **exact next step**.

## Controlled Self-Improvement

When real engineering work reveals a verified, device-agnostic Android 16/17
platform change, broken command, or recurring pitfall—or disproves an existing
rule—update the owning skill reference or script surgically:

- Replace or refine stale guidance instead of appending anecdotes.
- Never add device-specific hacks, one-off bug stories, or speculative advice.
- Keep edits within the enforced size caps (`AGENTS.md` <= 2.5 KB,
  non-vendored `SKILL.md` <= 3.5 KB, non-vendored `references/*.md` <= 20 KB)
  and pass `tests/test_skills.py`.

## Install & Migration

Previous skill folders (`rom-device-dev`, `read-android-source`,
`reverse-engineering-cherry-picking`, `aosp-clo-research-port`,
`agent-collaboration`, `reverse-engineer-anything`) were consolidated or removed.
Re-run `install.sh` to link the current skills and prune dangling symlinks from
old checkouts:

```sh
git clone https://github.com/fuzailmansuri/agent-skills ~/agent-skills
bash ~/agent-skills/install.sh          # links current skills & prunes stale links
bash ~/agent-skills/install.sh --list   # where each skill is linked
bash ~/agent-skills/install.sh --to /path/to/skills  # only this destination
```

| Agent | Where it reads skills |
|---|---|
| Claude Code | `~/.claude/skills/` |
| OpenAI Codex CLI | `~/.agents/skills/` and `~/.codex/skills/` |
| Gemini CLI | `~/.gemini/skills/` |
| Antigravity CLI | `~/.gemini/config/skills/` |
| Anything with SKILL.md | `bash install.sh --to DIR` |
| Agents without skills | point them at `AGENTS.md` or open this repo |
| Chat-only models | paste `dist/<skill>.md` |

## Requirements & Validation

Scripts use Python 3.8+ (stdlib only) and Bash (`upstream-diff.sh` requires
Bash 4+). GitHub helpers require authenticated `gh`. Run after any change:

```sh
python -m unittest discover -s tests -v
bash bundle.sh
git diff --check
```

## Layout

```
skills/<name>/SKILL.md         instructions (Agent Skills format)
skills/<name>/references/*.md  detail, loaded on demand
skills/<name>/scripts/*        tools the skill runs (aosp-porting)
skills/<name>/CREDITS.md       required for vendored skills
dist/<name>.md                 single-file bundles (./bundle.sh)
_personal/                     gitignored private device data (never pushed)
.agent-handoff.md              gitignored cross-agent resume state (in target repos)
AGENTS.md                      index and operating rules
```
