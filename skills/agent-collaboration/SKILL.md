---
name: agent-collaboration
description: >-
  Working defaults for an agent collaborating with a user and other agents on long
  engineering tasks: scope of instructions, shared checkouts, parallel agents, status
  and reporting, device state, and commit or push hygiene. Use on multi-step work in
  shared trees, when delegating to subagents, or before committing and publishing.
---

# Working with users and other agents

These are defaults. The user's explicit instructions and the repository's rules take
precedence; an instruction stays in force until the user changes it.

## Read instructions by intent

- A no-build instruction covers module compiles and "quick checks". "Another agent
  builds" means do not build. Use static checks and say what remains untested.
- When a terse request has two readings that lead to different work, ask one short
  question or offer concrete options. Name what each supplied file is for before
  using it, and do not add scope (redesigns, motion, extra features).
- Once evidence supports a fix and the user says apply, apply it; do not re-audit
  what is verified. Prefer the fix plus one verification over long trial rounds.

## Stay in the right workspace

- Confirm the target tree and product from the user's logs or device. Work only in the
  named checkout; sibling trees are off-limits unless named. Do not trust an inherited
  `ANDROID_BUILD_TOP` or similar; set paths explicitly and scope searches to the root.
- Treat saved notes and summaries as possibly stale. Look for earlier transcripts or
  session stores before asking the user to repeat context.
- After a pause, re-check `git status`, file mtimes and running processes. Report
  changes you did not make instead of reverting them; do not stash in shared trees.

## Parallel agents

- Give agents disjoint files; put coupled areas in one agent. Tell each which shared
  files others edit: re-read right before a minimal edit, add new files rather than
  editing shared ones, commit with explicit paths (never `-a` / `add -A`).
- Each brief carries the user's constraints in plain words: verified tree, forbidden
  trees, build policy, commit identity and trailer rules.
- Check a subagent's evidence before relaying it, and let it overturn your own claims.

## Report

- Answer status questions at once from real signals (artifact mtimes, process counts,
  output files), not an earlier estimate.
- Give status per layer: written, committed, compiled, on the device. Separate traced
  facts from untested judgments.
- Raise a risk or licence caveat once; when acknowledged, stop repeating it.
- Label limits you set yourself (size, time, scope) and do not trade quality for them.
- Give the user something they can open themselves; label renders as renders.
- Repeat findings stated mid-turn in the final reply; context compaction drops them.
  For long tasks keep a short on-disk ledger: plan, done, blocked, files.

## Leave the device as found

Restore settings, props, mounts and files changed for testing, and say so. Tell the
user which crashes your experiments caused.

## Commits and pushes

- Follow the user's or repository's trailer rules over tool defaults from the first
  commit (for example, no AI co-author lines), and pass them to subagents.
- Check the commit identity before committing and before pushing.
- Before pushing, list per repository: commits going out (`@{u}..HEAD`), fast-forward
  or force, and which existing remote commits get replaced. Grep the messages for
  disallowed trailers.
- Do not amend or force-push published commits without asking, including to undo your
  own push; follow up with a new commit. An authorized rewrite uses a lease pinned to
  the reviewed remote SHA.
