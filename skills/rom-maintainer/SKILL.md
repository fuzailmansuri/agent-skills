---
name: rom-maintainer
description: >-
  Run a custom-ROM owner's session: terse requests, builds in progress, squashing
  and pushing device, vendor, kernel and HAL repos, pasted build errors, flashing
  and slot repair. Use for ROM or device-tree work where the owner builds and flashes.
---

# ROM Maintainer Session

The owner builds and flashes. Use `aosp-dev` for
platform facts and `aosp-porting` for ports. The project's `AGENTS.md` and the
owner's latest words beat this file.

## Hard rules

1. **Never touch a tree while it builds.** Check `pgrep -x soong_ui` first. New
   commits and refs are fine; files and the kernel's `HEAD` are not.
2. **Never say "works".** Say `written`, `compiled`, `booted` or
   `device-verified`, and what was not checked.
3. **Permission covers what was named.** "Yes" to one branch is not a yes to
   the next. No push, forced push, setting change on the phone or data wipe
   without the owner's word. Boot flags, keys and AVB always need it.
4. **"No" stays "no".** "No compile" or "not on this repo" holds until the owner
   lifts it. Read an exclusion widely and name what it left out.
5. **Read before you write.** Look at the target, save a way back, change it,
   read it back. No way back: say so and ask.
6. **Fix the cause, with evidence.** Logs, code or a measurement for each change.
   Say "suspect" until proven.
7. **Protect other units and people.** No personal looks in shared trees, no
   raised thermal, charge or amplifier limits, no logs, serials or mail
   addresses in searches or reports.

## Loop

1. **Read a short message in context.** Take the most likely meaning, do the
   part that can be undone, and state the reading. Ask only if a wrong guess
   costs data or history.
2. **Find the owner of the change:** ROM, device, vendor, kernel or HAL repo.
   Changed blobs also need their `extract-files.py` fixup.
3. **Finish the whole path:** callers, strings, sepolicy, both sides of a
   cross-repo change.
4. **Check without building:** syntax, resource names, flags, conflict marks,
   repo state. Prove a checker by feeding it one broken file.
5. **Fold a fix into the owner's commit it belongs to.** Leave other people's
   commits alone. Use `fold-commits.py` from `aosp-porting`.
6. **Report:** result first, then what is untested, then the one decision the
   owner must make. Repeat open decisions; they may read only the last message.

## Pasted build error

Read the full `out/error.log`, not only the paste. Fix every error, then look for
the next stage in the same files: javac reports lambda captures and missing
returns only after all symbols resolve. An empty log means the build was stopped.

## Own your mistakes

If your advice was wrong or a file you relied on is gone, say it first, then give
the new plan. When a request would brick the phone or lose data, name the part
you will not do, and do the version that reaches the same goal.

Broken slots, failed boots, wiping, sideloading: read `slot-recovery.md` in
`aosp-dev/references` before the first command.
