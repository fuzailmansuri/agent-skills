---
name: aosp-clo-research-port
description: >-
  Research AOSP, CodeLinaro, LineageOS Gerrit, AOSPA and GitHub for an existing
  upstream solution before writing code, then port it as small, modular commits with
  full upstream credit. Use before implementing a fix or feature in an Android tree.
---

# Research first, then port

Assume upstream (AOSP, CodeLinaro, LineageOS, AOSPA, active device maintainers) has
already solved the problem. Look before writing new code.

## 1. Research

Record what each search covered. An empty or failed query is a coverage gap, not
proof that no fix exists.

- **Local checkouts first.** When the user names a sibling tree, read the local copy
  before a GitHub mirror; mirrors and default branches can lag.
- **LineageOS Gerrit** answers anonymous REST queries (drop the `)]}'` first line):
  ```sh
  curl -s 'https://review.lineageos.org/changes/?q=<query>&o=CURRENT_REVISION&o=CURRENT_COMMIT' | sed 1d
  curl -s 'https://review.lineageos.org/changes/<number>/revisions/current/patch?raw'
  ```
- **AOSPA Gerrit** may return nothing, or not answer, to logged-out clients. Use AOSPA's
  GitHub mirrors, an authenticated session or a user-supplied patch instead.
- **CodeLinaro** GitLab API gives per-file history at a tag (finds the real authors
  behind a bulk vendor import):
  ```sh
  curl -s 'https://git.codelinaro.org/api/v4/projects/clo%2Fla%2F<project>/repository/commits?ref_name=<tag>&path=<file>'
  ```
- **GitHub** search indexes default branches only; read other branches by path history.
- **AOSP / CLO tags:** use `read-android-source` to pin tags and symbols.

Summarize matching changes (URL, author, base) before editing. Prefer a source on the
same Android version and platform tag, and verify every dependency in the target.

## 2. Port

- Prefer `git cherry-pick -x` or a minimal adaptation over a rewrite. One purpose per
  commit (`<scope>: <subject>`); keep upstream formatting and headers.
- Between ROM families, map ROM-specific names (packages, vendor config paths) and
  check what the target base already ships.
- Reuse existing framework, Soong and HAL helpers instead of duplicating logic.
- Keep the upstream author, trailers and source URL. Ask when authorship is ambiguous.
  No AI attribution trailers.

For fetching, trial application, dependency checks and credit formatting, use
`reverse-engineering-cherry-picking` when available.
