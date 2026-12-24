# Upstream Research, Backporting & Integration

Fetch, vet, trial, backport, and credit upstream Android changes cleanly. Pass
`-h` to any script in `scripts/` for full CLI flags instead of guessing syntax.

## 1. Host Fetch Recipes (`fetch-patch.py` supports all URL forms)

| Host | Read / Fetch / Search | Limits |
|---|---|---|
| GitHub (`gh api`) | `repos/O/R/commits/SHA`, `compare/A...B`, `pulls/N` (`Accept: application/vnd.github.patch`); `commits?sha=BR&path=P&per_page=100`; `contents/P?ref=BR` (`raw`); `git/trees/BR?recursive=1`; `gh search code 'SYM repo:O/R'` | `gh search code` indexes default branch only. Check pagination and `truncated` on trees. Cross-fork compare returns 404 outside one fork network. |
| GitLab / CodeLinaro (`git.codelinaro.org`) | Patch: `/-/commit/SHA.patch`, `/-/merge_requests/N.patch`. Path log at tag: `/api/v4/projects/GROUP%2FPROJECT/repository/commits?ref_name=REF&path=P`. Raw: `/-/raw/REF/PATH`. | `LA.QSSI.*`, `LA.VENDOR.*`, and `KERNEL.PLATFORM.*` tags are per-repo. If CLO times out, inspect a verified mirror's pure upstream merge parent (`FETCH_HEAD^2`). |
| Googlesource (`android`, `kernel/common`) | Commit JSON: `PROJECT/+/SHA?format=JSON`; diff: `+/SHA%5E%21/?format=TEXT` (base64); raw: `+/REF/PATH?format=TEXT`; branch tip: `+/refs/heads/BR?format=JSON` | Strip leading `)]}'` before JSON parsing. Anonymous `+log` with a path can return 401; walk `parents` from branch tip. |
| Gerrit (`android-review`, `review.lineageos.org`) | Search: `/changes/?q=project:P+status:merged+file:PATH&n=25` (strip `)]}'`). Patch: `/changes/N/revisions/current/patch` (base64). Meta: `/revisions/current/commit`. | Pin patchset or merged SHA. Some Gerrit hosts block anonymous search—use authenticated clients or GitHub mirrors. |
| `kernel.org` cgit / lore | cgit `/commit/?id=SHA` -> `/patch/?id=SHA`; lore `https://lore.kernel.org/all/MSGID/raw` | Verify branch context and prerequisite series. |

Prefer an existing local sibling checkout before remote mirrors when the user
names one; mirrors and default branches can lag. Record search boundaries when
a query returns nothing.

## 2. Vet & Trial Before Applying

1. **Check follow-ups:** Run `python scripts/followups.py O/R SHA --branch BR`
   (GitHub). Review `REVERT`, `MENTION`, and `FIX` hits; check path renames and
   older-dated commits separately.
2. **Audit every dependency in the target:** Read the full diff and confirm
   each referenced Java/C++/Rust symbol, `Android.bp` module, frozen AIDL
   version (`versions_with_info`), `aconfig` flag, SELinux macro/type, VINTF
   declaration, property, and Kconfig symbol exists in the target tree.
3. **Trial in a throwaway worktree:** Run
   `python scripts/fetch-patch.py REF -C OUR_REPO --check` (add `--map` /
   `--include` / `--exclude` when paths differ). This runs `git am -3` in an
   isolated worktree without touching the active checkout.

| Trial Outcome | Action |
|---|---|
| Applies cleanly | `fetch-patch.py ... -C REPO --am` or `git cherry-pick -x SHA`. Keep upstream subject when the change is identical. |
| Relocated directory | Use `--map OLD/=NEW/` per series; adapt SELinux/build glue and credit as adapted port. |
| Partial / multi-field delta | Use `--include`/`--exclude`, compare local struct/class fields, keep local state resets, omit unported-feature fields. |
| Conflicts | Read upstream commit's parent, upstream commit, and target file. Resolve to intent without dropping local fixes. |
| Shallow clone (`-3` lacks preimage) | Use plain `git am` or `git apply --reject`, resolve `.rej` hunks, and restore authorship. |
| Whole-file import temptation | Never blind-copy a whole file; diff target history first so local commits are not silently reverted. |

## 3. Backporting Protocol (Divergent Android / Kernel / HAL Bases)

When porting newer mainline, Android 17, or CLO commits down to Android 16 (or
across kernel/HAL generations):

1. **Map version deltas:** Compare framework APIs, `aconfig` flags, AIDL/HIDL
   interface versions, Soong module names, `sepolicy` macros (`priv_app_36` etc.
   in Android 17), and kernel KMI / header signatures between source and target.
2. **Trace prerequisites & reverts:** Walk parent commits in the touched paths
   for helper refactors or data-structure changes the commit assumes, and check
   later commits for fixes or reverts.
3. **Preserve ABI & VINTF contracts:** Never break frozen AIDL hashes,
   LL-NDK boundaries, or VINTF compatibility matrices (`<hal optional="true">`
   is unsupported in Android 16+). Keep vendor libraries self-contained (no VNDK
   assumptions).
4. **Verify callers & runtime assumptions:** Grep every caller of changed
   functions, check permissions (`USER_ALL` observers, cross-user checks), init
   triggers, and 16 KB ELF alignment where native code is touched.
5. **Document every deviation:** List each adapted API, omitted hunk, or
   compatibility shim explicitly in the commit body and `.agent-handoff.md`.

## 4. Upstream Sync & Parallel-Tree Curation

- **Maintainer branch sync:** Run `bash scripts/upstream-diff.sh` from a
  checkpoint SHA (`_personal/` sync log).
  - `HAVE`: no-op on cumulative trial tree—still diff trees
    (`git diff OUR_REF UP_REF -- PATH`) before assuming missing work, as
    upstream may re-import under new subjects.
  - `CLEAN`: applies cleanly in order; still verify semantic deps and cross-repo
    `refs:` hints. Recheck later commits if you skip an earlier `CLEAN` commit.
  - `CONFLICT`: inspect both sides and hand-port only if standalone.
- **Parallel device forks:** Never blanket-merge diverged forks. Treat
  `git cherry` patch-ids as seeds only (squashes break patch-ids). Curate
  **fix-class** commits (crashes, policy, lifecycle bugs) over **state-class**
  commits (subjective tuning), and verify every node/threshold against the
  target hardware before keeping it.
- **Vendor repos without cloning:** Use `vendor-tree-diff.py` to compare GitHub
  trees, `blob-drops.sh` for net `proprietary-*.txt` deltas, and
  `vendor-api-commit.py` (dry run first; `--apply` fast-forwards only) while
  updating device-tree lists in the same change set.

## 5. Credit, Commit Body Standard & History Surgery

**Policy:** The project's own commit rules win over the table below. Human credit only; **never** add AI attribution trailers. Forked
third-party skills keep full original `CREDITS.md` and `LICENSE`; borrowed
methods cite source URL + SHA. Personal fork maps and sync logs stay in
gitignored `_personal/`.

| Commit Type | Author | Trailers & Body |
|---|---|---|
| Straight pick (`cherry-pick -x` / `am`) | Upstream author | Upstream message + `(cherry picked from commit SHA)` |
| Adapted / squashed port | Primary upstream author | Upstream subject if unchanged; `Based on <URL/FULLSHA>`; `Co-authored-by:` for other upstream authors + porter; `Signed-off-by: <you>` |
| Mirror follow-up (e.g., vendor drop matching DT pick) | You (target `git config`) | `Matches <URL/FULLSHA>`; `Co-authored-by: <them>`; `Signed-off-by: <you>` |
| Original work | You (target `git config`) | `Signed-off-by: <you>` |

Always set `GIT_AUTHOR_*` and `GIT_COMMITTER_*` per command if needed rather
than mutating global git config. Preserve Gerrit `Change-Id:` only when
continuing the same Gerrit review.

### Required Commit Body & Handoff Fields

Every commit body must state:
- **Root cause** and **exact scope** of the change
- **Upstream SHA/URL** (if ported/backported, plus **exact adaptations/deviations**)
- **Verification state**: `written` | `committed` | `compiled` | `device-verified`
- **Known side-effects** or remaining gaps

For multi-step or paused tasks, maintain gitignored `.agent-handoff.md` in the
target repo root with: goal, verified facts (file paths/SHAs/URLs), modified
files, dead ends already ruled out, and the exact next step.

### History Surgery (Explicitly Authorized Rewrites Only)

Never rewrite or force-push published history without explicit authorization.
When authorized:
1. Create an unpushed `backup/pre-<what>` branch and record `HEAD^{tree}`.
2. Run in an isolated worktree if a build uses the main checkout.
3. Run passes in order:
   - Normalize author variants by **email** (`filter-branch --env-filter`).
   - Delete net-zero pairs only after patch-level verification (or adjacent
     `tree(A^) == tree(B)`).
   - Fold fixes with `python scripts/fold-commits.py`: it leaves files alone,
     works for non-adjacent commits, and stops if the final tree would differ.
     Intermediate trees are not built, so say so.
   - Inject missing trailers via `--msg-filter` (grep first to avoid dupes).
   - Split bulk "import" commits using `python scripts/hunk-coverage.py`,
     assigning each upstream commit once and grouping leftovers by subsystem.
4. Assert `git diff --quiet <old_head> HEAD` (and `OLD_TREE == NEW_TREE` for
   history-only cleanups) and verify `git log --format='%an <%ae>'`.
5. Push once with `--force-with-lease=refs/heads/BRANCH:REVIEWED_SHA` (never
   unconditional `--force`); delete `refs/original/*` after verifying.

Practical limits met while doing the above:
- **Backups:** `git bundle create FILE REF` needs a ref name, not a bare SHA
  (make a branch first). Prove a bundle by cloning it before deleting anything.
- **LFS repos:** Set `GIT_LFS_SKIP_SMUDGE=1` for worktrees and rebases that do
  not touch the LFS files; the smudge filter otherwise fails without the objects.
- **Shallow refs** cannot seed a new branch in another clone; fetch the full
  branch from the remote instead.
- **Someone else rewrote the same commits:** Before pushing, fetch the remote
  tip. If `git diff --quiet REMOTE_TIP LOCAL_BASE` shows identical trees under
  different SHAs, put the new commit on the remote tip instead of forcing.
- **Deleting branches or repos:** Move the default branch first, back up each
  ref, and never delete a branch that only mirrors the fork parent's default.

### Reverting a Feature That Spans Repos

Dropping a feature (for example an in-tree HAL replacing a stock blob) is not
one revert. List every repo the original change touched and undo each:
- **Device tree:** `PRODUCT_PACKAGES`, soong config, namespaces,
  `proprietary-files.txt`, `genfs_contexts` / `file_contexts`, init `.rc`.
- **Vendor repo:** the blobs themselves plus the generated `Android.bp` / `.mk`
  entries; confirm restored blobs match the current stock build byte for byte.
- **Hardware / common repo:** the HAL, its sepolicy, and any root `Android.bp`
  namespace file a later, unrelated commit still depends on.
- **Manifest:** projects the old layout needs.
Then diff the result against the reference tree you are matching, per path.

## 6. Static Verification Limits (`preflight.py`)

Run `python scripts/preflight.py --dt DT [--hw HW ...] [--vendor O/R@REF]` when
builds are unavailable or prohibited. Zero errors means no matching heuristic
findings in the supplied inputs—it **never** proves Soong builds, neverallow
compliance, merged VINTF validity, 16 KB alignment, ABI compatibility, or boot.

| Area | What breaks beyond `preflight.py` | Manual check |
|---|---|---|
| Soong / `Android.bp` | Missing `shared_libs`/`rustlibs`/`required`, `Android.mk` debt | `git grep 'name: "X"'` in defining repo |
| AIDL / HIDL | Unfrozen version or removed `<hal optional="true">` in 16+ | Inspect `versions_with_info`, `assemble_vintf` |
| Linker / VNDK | Cross-partition `dlopen` blocked without VNDK | Check `system/linkerconfig` namespaces, LL-NDK |
| SELinux | Missing macros, neverallows, Android 17 `*_36` domains | Grep platform `sepolicy`, compile `selinux_policy` |
| Priv-apps / Resources | Missing privapp allowlist XML, missing overlay target res | Inspect partition allowlists & target `res/values` |
| Kernel / KMI | Missing Kconfig symbol, `modules.load*` order, KMI CRC skew | Grep kernel tree & `modules.dep` |
