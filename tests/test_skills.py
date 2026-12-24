"""Offline behavior checks; all filesystem and Git mutations use temporary paths."""
import contextlib
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills/aosp-porting/scripts'
PONYTAIL_BLOBS = {
    'SKILL.md': 'd64edd32265ba21cbf5270158f04e97d96925f27',
    'LICENSE': '715d483338cea4365f0d91a27799cf61226d6bcf',
    'CREDITS.md': '8575e435fad7bae99ab88a13714e2d8aa78ee47c',
}


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git_blob_sha1(data):
    header = ('blob %d\0' % len(data)).encode('ascii')
    return hashlib.sha1(header + data).hexdigest()


class SkillTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM='1', PYTHONDONTWRITEBYTECODE='1')
        for key in list(self.env):
            if key.startswith(('GIT_AUTHOR_', 'GIT_COMMITTER_')):
                del self.env[key]

    def run_command(self, args, cwd=None, check=True):
        result = subprocess.run([str(a) for a in args], cwd=cwd or self.work,
                                env=self.env, capture_output=True, text=True, timeout=30)
        if check:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def git(self, repo, *args):
        return self.run_command(['git', '-C', repo, *args]).stdout.strip()

    def init_repo(self, name):
        repo = self.work / name
        self.run_command(['git', 'init', '-q', repo])
        self.git(repo, 'config', 'user.name', 'Fixture Engineer')
        self.git(repo, 'config', 'user.email', 'fixture@example.invalid')
        return repo

    def commit(self, repo, name, content, subject):
        (repo / name).write_bytes(content.encode('utf-8'))
        self.git(repo, 'add', name)
        self.git(repo, 'commit', '-qm', subject)
        return self.git(repo, 'rev-parse', 'HEAD')

    def test_help_without_identity_or_network(self):
        scripts = sorted(SCRIPTS.glob('*.py')) + sorted(SCRIPTS.glob('*.sh'))
        scripts += [ROOT / 'install.sh', ROOT / 'bundle.sh']
        for script in scripts:
            with self.subTest(script=script.name):
                runtime = sys.executable if script.suffix == '.py' else 'bash'
                result = self.run_command([runtime, script, '-h'])
                self.assertTrue(result.stdout.strip())

    def test_preflight_rejects_missing_and_empty_inputs(self):
        for directory in [self.work / 'missing', self.work]:
            result = self.run_command([sys.executable, SCRIPTS / 'preflight.py',
                                       '--dt', directory], check=False)
            self.assertNotEqual(result.returncode, 0)
        (self.work / 'device.mk').write_text('PRODUCT_DEVICE := fixture\n', encoding='utf-8')
        self.run_command([sys.executable, SCRIPTS / 'preflight.py', '--dt', self.work])
        result = self.run_command([sys.executable, SCRIPTS / 'preflight.py', '--dt',
                                   self.work, '--hw', self.work / 'missing'], check=False)
        self.assertNotEqual(result.returncode, 0)

    def test_preflight_detects_typed_property_conflicts(self):
        module = load('preflight')
        (self.work / 'property_contexts').write_text(
            'vendor.fixture u:object_r:first_prop:s0 exact string\n'
            'vendor.fixture u:object_r:second_prop:s0 exact string\n',
            encoding='utf-8')
        module.check_sepolicy([str(self.work)])
        self.assertEqual(len(module.ERRORS), 1)
        self.assertIn('first_prop', module.ERRORS[0][1])
        self.assertIn('second_prop', module.ERRORS[0][1])

    def test_preflight_counts_same_file_declarations_once_per_scan(self):
        module = load('preflight')
        (self.work / 'types.te').write_text('type fixture, domain;\ntype fixture, domain;\n', encoding='utf-8')
        module.check_sepolicy([str(self.work), str(self.work)])
        self.assertEqual(len(module.ERRORS), 1)
        (self.work / 'types.te').write_text('type fixture, domain;\n', encoding='utf-8')
        module.ERRORS.clear()
        module.check_sepolicy([str(self.work), str(self.work)])
        self.assertEqual(module.ERRORS, [])

    def test_preflight_scope_normalizes_windows_and_posix_paths(self):
        module = load('preflight')
        self.assertEqual(module.policy_scope(r'C:\tree\device\sepolicy\vendor'), 'vendor')
        self.assertEqual(module.policy_scope('/tree/device/sepolicy/private'), 'private')
        self.assertEqual(module.policy_scope(r'C:\tree\device\sepolicy\public'), 'public')

    def test_preflight_vendor_dir_paths_are_posix(self):
        module = load('preflight')
        vendor_dir = self.work / 'vendor'
        lib_dir = vendor_dir / 'proprietary' / 'lib'
        lib_dir.mkdir(parents=True)
        (lib_dir / 'x.so').write_bytes(b'')
        vendor = module.Vendor(None, str(vendor_dir))
        self.assertIn('proprietary/lib/x.so', vendor.files)
        self.assertTrue(all('\\' not in p for p in vendor.files))

    def test_preflight_rejects_malformed_and_duplicate_vintf(self):
        module = load('preflight')
        module.check_vintf([('broken.xml', '<manifest>')])
        self.assertEqual(len(module.ERRORS), 1)
        module.ERRORS.clear()
        hal = '<hal format="aidl"><name>vendor.fixture</name><fqname>IFoo/default</fqname></hal>'
        module.check_vintf([('duplicate.xml', '<manifest>' + hal * 2 + '</manifest>')])
        self.assertEqual(len(module.ERRORS), 1)

    def test_mapping_does_not_rewrite_hunk_payload(self):
        module = load('fetch-patch')
        header = ('diff --git a/old/file b/old/file\n'
                  '--- a/old/file\n+++ b/old/file\n')
        payload = '@@ -1 +1 @@\n--- a/old/payload\n+++ b/old/payload\n'
        result, _, _ = module.rewrite(header + payload, [('old/', 'new/')], [], [])
        self.assertIn('--- a/new/file\n+++ b/new/file', result)
        self.assertTrue(result.endswith(payload))
        quoted = 'diff --git "a/a b" "b/a b"\n'
        self.assertEqual(module.rewrite(quoted, [], [], [])[0], quoted)

    def test_patch_trial_uses_target_identity_and_relative_mbox(self):
        source = self.init_repo('source')
        self.commit(source, 'file', 'before\n', 'Initial')
        target = self.work / 'target'
        self.run_command(['git', 'clone', '-q', source, target])
        self.git(target, 'config', 'user.name', 'Target Engineer')
        self.git(target, 'config', 'user.email', 'target@example.invalid')
        before = self.git(target, 'rev-parse', 'HEAD')
        self.commit(source, 'file', 'after\n', 'Fix fixture')
        patch_text = self.run_command(['git', '-C', source, 'format-patch', '-1', '--stdout']).stdout
        (self.work / 'input.mbox').write_bytes(patch_text.replace('\r\n', '\n').encode('utf-8'))
        self.run_command([sys.executable, SCRIPTS / 'fetch-patch.py', 'input.mbox',
                          '-o', 'output.mbox', '-C', target, '--check'])
        self.assertEqual(self.git(target, 'rev-parse', 'HEAD'), before)
        self.assertEqual((target / 'file').read_text(encoding='utf-8'), 'before\n')
        self.assertEqual(self.git(target, 'status', '--porcelain'), '')
        self.assertEqual(len(self.git(target, 'worktree', 'list').splitlines()), 1)

    def test_fetch_patch_writes_utf8_lf_mbox(self):
        source = self.init_repo('source')
        self.commit(source, 'file', 'before\n', 'Initial')
        self.commit(source, 'file', 'after\n', 'Fix fixture')
        patch_text = self.run_command(['git', '-C', source, 'format-patch', '-1', '--stdout']).stdout
        patch_text = patch_text.replace('\r\n', '\n')
        patch_text = re.sub(r'^From: .*$', 'From: Jörg Ünïcode <jorg@example.invalid>', patch_text, count=1, flags=re.M)
        patch_text = patch_text.replace('Fix fixture\n\n', 'Fix fixture\n\nü\n\n', 1)
        input_mbox = self.work / 'unicode.mbox'
        out_mbox = self.work / 'out.mbox'
        input_mbox.write_bytes(patch_text.encode('utf-8'))
        self.run_command([sys.executable, SCRIPTS / 'fetch-patch.py', str(input_mbox), '-o', str(out_mbox)])
        out_bytes = out_mbox.read_bytes()
        out_bytes.decode('utf-8')
        self.assertIn('Jörg'.encode('utf-8'), out_bytes)
        self.assertNotIn(b'\r\n', out_bytes)

    def test_upstream_same_subject_is_not_have(self):
        source = self.init_repo('source')
        self.commit(source, 'first', 'base\n', 'Initial')
        base = self.git(source, 'rev-parse', 'HEAD')
        self.git(source, 'checkout', '-qb', 'upstream')
        change = self.commit(source, 'first', 'changed\n', 'Device: Fix')
        self.git(source, 'checkout', '-qb', 'fork', base)
        self.commit(source, 'second', 'different change\n', 'Device: Fix')
        target = self.work / 'target'
        self.run_command(['git', 'clone', '-q', '--branch', 'fork', source, target])
        self.git(target, 'config', 'user.name', 'Target Engineer')
        self.git(target, 'config', 'user.email', 'target@example.invalid')
        before = self.git(target, 'rev-parse', 'HEAD')
        result = self.run_command(['bash', SCRIPTS / 'upstream-diff.sh', '-C', target,
                                   '-u', source, '-b', 'upstream', '-f', 'HEAD'])
        self.assertRegex(result.stdout, r'CLEAN\s+' + change[:8])
        self.assertEqual(self.git(target, 'rev-parse', 'HEAD'), before)
        self.assertEqual(self.git(target, 'status', '--porcelain'), '')

    def test_upstream_reverted_patch_is_not_have(self):
        repo = self.init_repo('source')
        base = self.commit(repo, 'file', 'before\n', 'Initial')
        self.git(repo, 'checkout', '-qb', 'upstream')
        change = self.commit(repo, 'file', 'after\n', 'Fix fixture')
        self.git(repo, 'checkout', '-qb', 'fork')
        self.git(repo, 'revert', '--no-edit', change)
        result = self.run_command(['bash', SCRIPTS / 'upstream-diff.sh', '-C', repo,
                                   '-u', repo, '-b', 'upstream', '-f', 'fork', '-s', base])
        self.assertRegex(result.stdout, r'CLEAN\s+' + change[:8])
        self.assertEqual((repo / 'file').read_text(encoding='utf-8'), 'before\n')

    def test_fold_commits_keeps_files_authors_and_uncommitted_edits(self):
        repo = self.init_repo('source')
        base = self.commit(repo, 'a', 'one\n', 'Initial')
        target = self.commit(repo, 'a', 'two\n', 'Feature')
        self.commit(repo, 'b', 'other\n', 'Unrelated')
        fix = self.commit(repo, 'a', 'three\n', 'Fix feature')
        tree = self.git(repo, 'rev-parse', 'HEAD^{tree}')
        (repo / 'b').write_text('uncommitted\n', encoding='utf-8')
        script = [sys.executable, SCRIPTS / 'fold-commits.py', '-C', repo, '--base', base]
        self.run_command([*script, f'{target}<{fix}|Better feature'])
        self.assertEqual(self.git(repo, 'rev-parse', 'HEAD'), fix)
        self.run_command([*script, '--switch', f'{target}<{fix}|Better feature'])
        self.assertEqual(self.git(repo, 'rev-parse', 'HEAD^{tree}'), tree)
        self.assertEqual(self.git(repo, 'log', '--format=%s').split('\n'),
                         ['Unrelated', 'Better feature', 'Initial'])
        self.assertEqual(self.git(repo, 'show', 'HEAD~1:a'), 'three')
        self.assertEqual((repo / 'b').read_text(encoding='utf-8'), 'uncommitted\n')
        self.assertEqual(self.git(repo, 'rev-parse', f'refs/backup/before-fold-{fix[:12]}'), fix)
        head = self.git(repo, 'rev-parse', 'HEAD')
        bad = self.run_command([*script, '--switch', 'HEAD<HEAD~1'], check=False)
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(self.git(repo, 'rev-parse', 'HEAD'), head)

    def test_empty_blob_list_is_valid(self):
        repo = self.init_repo('source')
        old = self.commit(repo, 'proprietary-files.txt', '# empty\n', 'Initial')
        new = self.commit(repo, 'proprietary-files.txt', 'vendor/lib64/libfixture.so\n', 'Add blob')
        result = self.run_command(['bash', SCRIPTS / 'blob-drops.sh', '-C', repo, old, new])
        self.assertIn('added 1', result.stdout)

    def test_followup_search_paginates(self):
        module = load('followups')
        calls = []

        def fake(path):
            calls.append(path)
            return [{'sha': str(i)} for i in range(100)] if path.endswith('&page=1') else [{'sha': 'last'}]

        with patch.object(module, 'gh', side_effect=fake):
            self.assertEqual(len(list(module.pages('endpoint?sha=pinned'))), 101)
        self.assertEqual(len(calls), 2)

    def test_credit_for_users_own_upstream_commit(self):
        module = load('credit')
        response = {'commit': {'author': {'name': 'Engineer', 'email': 'a@example.invalid'},
                               'message': 'Own original change'}, 'html_url': 'https://example.invalid/commit/1'}
        output = io.StringIO()
        with patch.object(sys, 'argv', ['credit.py', 'O/R', 'SHA', '--me', 'Engineer <a@example.invalid>']), \
             patch.object(module, 'gh', return_value=response), contextlib.redirect_stdout(output):
            module.main()
        self.assertIn('author: Engineer <a@example.invalid>', output.getvalue())
        self.assertNotIn('Co-authored-by:', output.getvalue())

    def test_live_avc_read_failure_is_not_success(self):
        module = load('avc2rules')
        failure = subprocess.CompletedProcess([], 1, '', 'permission denied')
        with patch.object(sys, 'argv', ['avc2rules.py', '--live']), \
             patch.object(module.subprocess, 'run', return_value=failure), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(module.main(), 1)

    def vendor_fixture(self, args, moved=False):
        module = load('vendor-api-commit')
        bp = 'cc_prebuilt_library_shared {\n    name: "libfixture",\n    srcs: ["proprietary/libfixture.so"],\n}\n'
        files = {'Android.bp': bp.encode(), 'fixture-vendor.mk': b'PRODUCT_PACKAGES += libfixture\n',
                 'proprietary/libfixture.so': b'fixture', 'proprietary/bin/helper': b'original'}
        entries = [{'path': p, 'type': 'blob', 'mode': '100755' if p.endswith('/helper') else '100644',
                    'sha': hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()}
                   for p, data in files.items()]
        writes = []
        reads = 0

        def api(path, method='GET', body=None, raw=False):
            nonlocal reads
            if method != 'GET':
                writes.append((path, method, body))
                return {'sha': 'new-commit' if path.endswith('/git/commits') else 'new-object'}
            if path.endswith('/git/ref/heads/main'):
                reads += 1
                return {'object': {'sha': 'moved' if moved and reads > 1 else 'base'}}
            if path.endswith('/git/commits/base'):
                return {'tree': {'sha': 'base-tree'}}
            if '/git/trees/' in path:
                return {'tree': entries, 'truncated': False}
            if '/contents/' in path:
                return files[path.split('/contents/', 1)[1].split('?', 1)[0]]
            if '/compare/' in path:
                return {'files': [{'filename': 'proprietary/bin/helper', 'status': 'modified'}]}
            raise AssertionError(path)

        failure = None
        with patch.object(sys, 'argv', ['vendor-api-commit.py', '--repo', 'O/R', '--branch', 'main', *args]), \
             patch.object(module, 'gh', side_effect=api), \
             patch.object(module, 'me', return_value='Engineer <engineer@example.invalid>') as identity, \
             contextlib.redirect_stdout(io.StringIO()):
            try:
                module.main()
            except SystemExit as exc:
                failure = exc.code
            if '--apply' not in args:
                identity.assert_not_called()
        return writes, failure

    def test_vendor_dry_run_and_identical_put_do_not_write(self):
        replacement = self.work / 'helper'
        replacement.write_bytes(b'changed')
        args = ['--put', f'{replacement}=proprietary/bin/helper']
        writes, failure = self.vendor_fixture(args)
        self.assertIsNone(failure)
        self.assertEqual(writes, [])
        replacement.write_bytes(b'original')
        writes, failure = self.vendor_fixture(args + ['--apply', '-m', 'No change'])
        self.assertIsNone(failure)
        self.assertEqual(writes, [])

    def test_vendor_apply_preserves_executable_mode(self):
        replacement = self.work / 'helper'
        replacement.write_bytes(b'changed')
        writes, failure = self.vendor_fixture(['--put', f'{replacement}=proprietary/bin/helper',
                                               '--apply', '-m', 'Update helper'])
        self.assertIsNone(failure)
        tree = next(body for path, method, body in writes if path.endswith('/git/trees'))
        self.assertEqual(tree['tree'][0]['mode'], '100755')
        self.assertEqual(writes[-1][1], 'PATCH')
        self.assertFalse(writes[-1][2]['force'])

    def test_vendor_rejects_stale_branch_and_build_file_bypass(self):
        replacement = self.work / 'helper'
        replacement.write_bytes(b'changed')
        writes, failure = self.vendor_fixture(['--put', f'{replacement}=proprietary/bin/helper',
                                               '--apply', '-m', 'Update helper'], moved=True)
        self.assertIsNotNone(failure)
        self.assertEqual(writes, [])
        writes, failure = self.vendor_fixture(['--put', f'{replacement}=Android.bp'])
        self.assertIsNotNone(failure)
        self.assertEqual(writes, [])
        writes, failure = self.vendor_fixture(['--drop-file', 'Android.bp'])
        self.assertIsNotNone(failure)
        self.assertEqual(writes, [])

    def test_installer_scopes_destinations_and_preserves_foreign_links(self):
        probe_dir = self.work / 'probe'
        probe_dir.mkdir()
        try:
            (self.work / 'probe-link').symlink_to(probe_dir, target_is_directory=True)
        except OSError:
            self.skipTest('symlinks need privilege on this host')
        target = self.work / 'agent skills'
        target.mkdir()
        foreign = self.work / 'foreign'
        foreign.mkdir()
        link = target / 'aosp-dev'
        link.symlink_to(foreign, target_is_directory=True)
        dangling = target / 'old-skill'
        dangling.symlink_to(ROOT / 'skills/old-skill', target_is_directory=True)
        self.run_command(['bash', ROOT / 'install.sh', '--to', target])
        self.assertFalse(dangling.is_symlink())
        self.assertEqual(link.resolve(), foreign)
        self.run_command(['bash', ROOT / 'install.sh', '--to', target, '--force'])
        self.assertEqual(link.resolve(), ROOT / 'skills/aosp-dev')
        backups = list(target.glob('aosp-dev.bak.*/aosp-dev'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].resolve(), foreign)
        self.run_command(['bash', ROOT / 'install.sh', '--to', target, '--remove'])
        self.assertFalse(link.is_symlink())
        self.assertEqual(backups[0].resolve(), foreign)
        self.assertNotEqual(self.run_command(['bash', ROOT / 'install.sh', '--to'], check=False).returncode, 0)

    def test_bundle_contains_source_and_upstream_notices(self):
        copy = self.work / 'repo'
        shutil.copytree(ROOT / 'skills', copy / 'skills', ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy2(ROOT / 'bundle.sh', copy / 'bundle.sh')
        self.run_command(['bash', copy / 'bundle.sh'])
        for skill in (copy / 'skills').iterdir():
            bundle = (copy / 'dist' / (skill.name + '.md')).read_text(encoding='utf-8')
            for path in [skill / 'SKILL.md', skill / 'CREDITS.md', skill / 'LICENSE', *skill.glob('references/*.md')]:
                if path.is_file():
                    self.assertIn(path.read_text(encoding='utf-8'), bundle)

    def test_size_guardrails(self):
        self.assertLessEqual(len((ROOT / 'AGENTS.md').read_bytes()), 2560)
        for skill in sorted((ROOT / 'skills').iterdir()):
            if not skill.is_dir() or skill.name == 'ponytail':
                continue
            skill_md = skill / 'SKILL.md'
            self.assertLessEqual(len(skill_md.read_bytes()), 3584, str(skill_md))
            for ref in sorted((skill / 'references').glob('*.md')):
                self.assertLessEqual(len(ref.read_bytes()), 20480, str(ref))

    def test_vendored_ponytail_is_byte_identical(self):
        ponytail = ROOT / 'skills/ponytail'
        for name, expected_sha in PONYTAIL_BLOBS.items():
            actual_sha = git_blob_sha1((ponytail / name).read_bytes())
            self.assertEqual(actual_sha, expected_sha, f'ponytail/{name} changed')

    def test_skill_frontmatter(self):
        for skill in sorted((ROOT / 'skills').iterdir()):
            if not skill.is_dir():
                continue
            text = (skill / 'SKILL.md').read_text(encoding='utf-8')
            self.assertTrue(text.startswith('---\n'), f'{skill.name}: missing frontmatter')
            fm = text.split('---', 2)[1]
            self.assertRegex(fm, rf'(?m)^name:\s*{re.escape(skill.name)}\s*$')
            self.assertRegex(fm, r'(?m)^description:\s*\S+')

    def test_dist_matches_skills(self):
        skill_names = {p.name for p in (ROOT / 'skills').iterdir() if p.is_dir()}
        dist_names = {p.stem for p in (ROOT / 'dist').glob('*.md')}
        self.assertEqual(dist_names, skill_names)

    def test_local_markdown_links_resolve(self):
        for path in [ROOT / 'README.md', ROOT / 'AGENTS.md', *ROOT.glob('skills/**/*.md')]:
            for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
                if '://' in target or target.startswith('#'):
                    continue
                destination = target.split('#', 1)[0]
                self.assertTrue((path.parent / destination).exists(), f'{path}: {target}')


if __name__ == '__main__':
    unittest.main()
