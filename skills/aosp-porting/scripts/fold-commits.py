#!/usr/bin/env python3
"""Fold commits into earlier ones without touching a single file.

New commits are built in the object store, so it is safe beside other work in
the checkout. Authors, dates and messages of the kept commits stay. It stops
unless the final tree is identical to the old one.

usage: fold-commits.py [-C REPO] --base REF [--switch] 'TARGET<SRC[,SRC...][|New subject]' ...

BASE is the last commit that stays as it is. Without --switch the result is only
stored as refs/fold/result. With it, the old tip is kept as
refs/backup/before-fold-<sha> and the branch moves; index and files do not.
Do not --switch a kernel while it builds: its version string reads HEAD.
Needs Git 2.40 or later.
"""
import argparse
import os
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('-C', dest='repo', default='.')
    ap.add_argument('--base', required=True)
    ap.add_argument('--switch', action='store_true')
    ap.add_argument('folds', nargs='+')
    args = ap.parse_args()

    def raw(*cmd, data=None, env=None):
        p = subprocess.run(['git', '-C', args.repo, *cmd], input=data,
                           capture_output=True, env=dict(os.environ, **(env or {})))
        if p.returncode:
            sys.exit(f"git {' '.join(cmd)[:160]}: {(p.stdout + p.stderr).decode(errors='replace').strip()}")
        return p.stdout

    def git(*cmd, **kw):
        return raw(*cmd, **kw).decode(errors='replace').strip()

    def commit_id(ref):
        return git('rev-parse', '--verify', ref + '^{commit}')

    old, base = commit_id('HEAD'), commit_id(args.base)
    # `git rebase`-style ranges hide merges, so refuse them.
    if git('rev-list', '--merges', f'{base}..{old}'):
        sys.exit('the range holds a merge commit')
    commits = git('rev-list', '--reverse', f'{base}..{old}').split()
    folds, subjects, gone = {}, {}, set()
    for spec in args.folds:
        left, sep, subject = spec.partition('|')
        target, lt, sources = left.partition('<')
        if not lt or not sources.strip():
            sys.exit(f'not TARGET<SRC: {spec}')
        target = commit_id(target.strip())
        sources = [commit_id(s.strip()) for s in sources.split(',')]
        for c in [target, *sources]:
            if c not in commits:
                sys.exit(f'{c[:12]} is not in {args.base}..HEAD')
        if target in folds or gone & set(sources) or len(set(sources)) != len(sources):
            sys.exit(f'commit used twice: {spec}')
        if any(commits.index(s) <= commits.index(target) for s in sources):
            sys.exit(f'sources must come after their target: {spec}')
        folds[target] = sorted(sources, key=commits.index)
        gone.update(sources)
        if sep:
            subjects[target] = subject.strip()
    if gone & set(folds):
        sys.exit('a target cannot be folded away itself')

    scratch = dict.fromkeys(('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL',
                             'GIT_COMMITTER_NAME', 'GIT_COMMITTER_EMAIL'), 'fold')
    tip = base
    for c in commits:
        if c in gone:
            continue
        top = tip
        for part in [c, *folds.get(c, [])]:
            tree = git('merge-tree', '--write-tree', f'--merge-base={part}^', top, part).split('\n')[0]
            top = git('commit-tree', tree, '-p', top, '-m', 'step', env=scratch)
        message = raw('cat-file', 'commit', c).split(b'\n\n', 1)[1]
        if c in subjects:
            _, nl, body = message.partition(b'\n')
            message = subjects[c].encode() + (nl or b'\n') + body
        fields = git('log', '-1', '--date=raw', '--format=%an%n%ae%n%ad%n%cn%n%ce%n%cd', c).split('\n')
        names = [f'GIT_{who}_{what}' for who in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL', 'DATE')]
        tip = git('commit-tree', tree, '-p', tip, '-F', '-', data=message, env=dict(zip(names, fields)))

    if git('rev-parse', tip + '^{tree}') != git('rev-parse', old + '^{tree}'):
        sys.exit('the final files would differ; nothing was changed')
    git('update-ref', 'refs/fold/result', tip)
    print(git('log', '--format=%h %an | %s', f'{base}..{tip}'))
    print(f'{len(commits)} commits -> {len(commits) - len(gone)}, final files identical')
    if args.switch:
        git('update-ref', f'refs/backup/before-fold-{old[:12]}', old)
        git('update-ref', '-m', 'fold-commits', 'HEAD', tip, old)
        print(f'switched; old tip: refs/backup/before-fold-{old[:12]}')


if __name__ == '__main__':
    main()
