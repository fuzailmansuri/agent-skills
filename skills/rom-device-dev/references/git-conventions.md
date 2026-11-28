# Git identity, credit and publishing

## Identity and messages

Read `git -C TARGET config user.name` and `user.email` before committing. Use the
user's intended configured identity; do not invent one or change global config.
A work email is not inherently wrong if it is the user's chosen identity.

Preserve authorship and source URLs for upstream work (upstream author first on `Author:`,
the local maintainer as `Committer:`). Use technical commit messages that explain behavior
and mechanism, with the repository's usual subsystem prefix (`<scope>: <subject>`), keeping
every commit line within 72 characters. Retain human credit unless the user explicitly asks to
omit credits on a given commit; never add AI attribution trailers. Avoid marketing or claims
of inspiration. Name an upstream project when it supplies relevant provenance.

Follow top device-maintainer commit discipline (`LineageOS`, `danascape`, `AKoskovich`,
`NullDebris`, `rbnj`): keep strictly one cohesive feature or subsystem per commit. Do not mix
unrelated overlays, props, SELinux rules, and vendor blobs into a multi-file catch-all commit,
and do not leave back-and-forth add/revert or iterative `device.mk` churn across commits when
preparing clean branch history. Preserve Gerrit Change-Id when continuing the same review;
adapt trailers to the actual destination. Use sign-offs according to the target's
contribution policy and the user's authority rather than treating generated text as a
substitute for that attestation.

## Remote operations

Stay within the requested repositories and actions. A local fix does not by itself
request publication or modification of upstream projects. Existing authorization
persists; do not ask again for an action already clearly authorized. Verify the
exact remote URL and branch before writing, and keep each org repository's GitHub
default branch aligned with the manifest's tracked revision. Check the effective manifest
when the published change is supposed to alter a ROM build.

## Requested history rewriting

Record local and remote tips and `HEAD^{tree}`, work inside an isolated throwaway worktree
(`/tmp/wt_*`) whenever a build may be reading the checked-out workspace, and assert
`git diff --quiet <old_head> HEAD` before updating refs or pushing. A history-only rewrite
must preserve the exact final tree (`OLD_TREE == NEW_TREE`) and original authorship; functional
changes need separate review. Update local `HEAD` atomically via
`git update-ref --no-deref HEAD <new> <old>` without mutating live build files.

For an explicitly authorized published-history rewrite, use
`git push --force-with-lease=refs/heads/BRANCH:REVIEWED_SHA`. A lease failure means
the remote moved: inspect it before proceeding. Never retry with unconditional
force. Detailed mechanics live in the cherry-picking skill's history-surgery guide.

Do not edit organization profiles, disclosures or unrelated documentation as a side
effect of a coding or credit task.
