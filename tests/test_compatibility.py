import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts/framework.py'
MANIFEST = json.loads((ROOT / 'contracts.json').read_text())
ART = 'artifact-envelope.v1'


def run(*args, cwd=None):
    return subprocess.run([str(a) for a in args], cwd=cwd, text=True, capture_output=True)


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.old = self.snapshot('old')
        self.new = self.snapshot('new', '1.1.0', '1.0.0')

    def snapshot(self, name, version='1.0.0', base=None):
        path = self.root / name
        path.mkdir()
        (path / 'SKILL.md').write_text(f'---\nname: nasty-framework\nversion: {version}\n---\n')
        m = copy.deepcopy(MANIFEST)
        m.update(framework_version=version, compatibility_base=base)
        for entry in m['contracts'].values():
            for relative in [entry['schema'], *entry['fixtures']]:
                dst = path / relative
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes((ROOT / relative).read_bytes())
        # The capability->artefact manifest references chapters and templates,
        # so synthetic snapshots must carry those trees or manifest() fails on
        # a missing reference path before the comparison under test runs.
        for tree in ('references', 'templates'):
            src = ROOT / tree
            if src.exists():
                shutil.copytree(src, path / tree, dirs_exist_ok=True)
        self.write(path / 'contracts.json', m)
        (path / 'CHANGELOG.md').write_text(f'# Changes\n\n## {version}\n\n- Test release.\n')
        return path

    def write(self, path, data):
        path.write_text(json.dumps(data, indent=2))

    def invoke(self, *args, expected=0, message=None):
        p = run(sys.executable, '-B', CLI, *args)
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        if message:
            self.assertIn(message, p.stdout + p.stderr)
        return p

    def compare(self, expected=0, message=None):
        return self.invoke('compare', '--base', self.old, '--candidate', self.new, expected=expected, message=message)

    def test_keeps_all_old_fixtures(self):
        self.compare(message='validated 18 historical fixtures')

    def test_rejects_mutated_schema_under_same_id(self):
        path = self.new / MANIFEST['contracts'][ART]['schema']
        data = json.loads(path.read_text())
        data['required'].append('new_required_field')
        self.write(path, data)
        self.compare(expected=1, message='changed schema under published ID')

    def test_rejects_deleted_contract_even_if_other_fixtures_pass(self):
        path = self.new / 'contracts.json'
        data = json.loads(path.read_text())
        data['contracts'].pop(ART)
        self.write(path, data)
        self.compare(expected=1, message='removed contract')

    def test_rejects_new_fixture_invalid_against_old_schema(self):
        manifest_path = self.new / 'contracts.json'
        manifest = json.loads(manifest_path.read_text())
        entry = manifest['contracts'][ART]
        data = json.loads((self.new / entry['fixtures'][0]).read_text())
        data['as_of'] = 'not a date'
        fixture = 'templates/fixtures/customer-support/artifacts/invalid-date.json'
        entry['fixtures'].append(fixture)
        self.write(self.new / fixture, data)
        self.write(manifest_path, manifest)
        self.compare(expected=1, message="is not a 'date-time'")

    def test_rejects_rewritten_history_even_if_it_still_validates(self):
        path = self.new / MANIFEST['contracts'][ART]['fixtures'][0]
        data = json.loads(path.read_text())
        data['title'] = 'Edited historical example'
        self.write(path, data)
        self.compare(expected=1, message='changed historical fixture')

    def test_additions_require_minor_release(self):
        path = self.new / 'contracts.json'
        data = json.loads(path.read_text())
        data['capabilities'].append('extra-capability')
        self.write(path, data)
        self.compare()
        data['framework_version'] = '1.0.1'
        self.write(path, data)
        (self.new / 'SKILL.md').write_text('---\nversion: 1.0.1\n---\n')
        (self.new / 'CHANGELOG.md').write_text('## 1.0.1\n')
        self.compare(expected=1, message='require a minor release')

    def test_major_requires_an_explicit_migration_process(self):
        self.new = self.snapshot('major', '2.0.0', '1.0.0')
        self.compare(expected=1, message='major upgrades require a separate migration')

    def test_manifest_cannot_read_files_outside_checkout(self):
        p = self.new / 'contracts.json'
        m = json.loads(p.read_text())
        m['contracts'][ART]['schema'] = '../old/templates/schema/artifact-envelope.schema.json'
        self.write(p, m)
        self.compare(expected=1, message='unsafe path')

    def test_manifest_rejects_symlinked_schema_inside_checkout(self):
        path = self.new / MANIFEST['contracts'][ART]['schema']
        copy_path = path.with_name('copy.json')
        path.rename(copy_path)
        path.symlink_to(copy_path.name)
        self.compare(expected=1, message='unsafe path')

    def git(self, path, *args):
        p = run('git', '-c', 'commit.gpgsign=false', '-c', 'tag.gpgSign=false', '-C', path, *args)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout.strip()

    def tagged(self, path, version):
        self.git(path, 'init', '-q')
        self.git(path, 'remote', 'add', 'origin', 'git@github.com:macropulse/nasty-framework.git')
        self.git(path, 'add', '.')
        self.git(path, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'fixture')
        self.git(path, 'tag', f'v{version}')
        return self.git(path, 'rev-parse', 'HEAD')

    def test_pin_requires_exact_release_and_clean_checkout(self):
        commit = self.tagged(self.old, '1.0.0')
        lock = self.root / 'nasty-framework.lock.json'
        args = ('--framework', self.old, '--lock', lock)
        self.invoke('pin', *args, '--capability', 'storage-artifacts', '--contract', ART, '--override', 'keep custom viewer')
        data = json.loads(lock.read_text())
        self.assertEqual(data['commit'], commit)
        self.assertEqual(data['capabilities'], ['storage-artifacts'])
        self.assertEqual(data['contracts'], [ART])
        self.assertEqual(data['overrides'], ['keep custom viewer'])
        self.invoke('check', *args)
        self.invoke('pin', *args, expected=1, message='already exists')
        data['commit'] = '0' * 40
        self.write(lock, data)
        self.invoke('check', *args, expected=1, message='commit mismatch')
        data['commit'] = commit
        self.write(lock, data)
        (self.old / 'SKILL.md').write_text('changed')
        self.invoke('check', *args, expected=1, message='checkout is not clean')

    def test_ci_uses_latest_released_ancestor_not_manifest_override(self):
        from os import environ
        self.tagged(self.old, '1.0.0')
        root = self.old
        self.git(root, 'switch', '-c', 'candidate')
        for name in ('contracts.json', 'SKILL.md', 'CHANGELOG.md'):
            (root / name).write_bytes((self.new / name).read_bytes())
        self.git(root, 'add', '.')
        self.git(root, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'candidate')
        # The real workflow executes the candidate helper via its checkout path.
        (root / 'scripts').mkdir()
        (root / 'scripts/framework.py').write_bytes(CLI.read_bytes())
        env = {k: v for k, v in environ.items() if k not in {'PR_BASE', 'GITHUB_REF'}}
        command = [sys.executable, '-B', str(ROOT / 'scripts/check_release.py'), '--candidate', str(root)]
        p = subprocess.run(command, env=env, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('validated 18 historical fixtures', p.stdout)
        m = json.loads((root / 'contracts.json').read_text())
        m['compatibility_base'] = None
        self.write(root / 'contracts.json', m)
        p = subprocess.run(command, env=env, text=True, capture_output=True)
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn('newest released ancestor: v1.0.0', p.stderr)

    def test_ci_allows_initial_release_without_ancestor(self):
        from os import environ
        root = self.snapshot('initial', '1.5.1', None)
        self.git(root, 'init', '-b', 'main')
        self.git(root, 'add', '.')
        self.git(root, '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid', 'commit', '-qm', 'initial')
        env = {k: v for k, v in environ.items() if k not in {'PR_BASE', 'GITHUB_REF'}}
        command = [sys.executable, '-B', str(ROOT / 'scripts/check_release.py'), '--candidate', str(root)]
        p = subprocess.run(command, env=env, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn('Initial 1.5.1 baseline; no previous release to compare.', p.stdout)

    def test_plan_preserves_adoption_scope_and_refuses_outdated_pin(self):
        self.tagged(self.old, '1.0.0')
        new_commit = self.tagged(self.new, '1.1.0')
        lock = self.root / 'nasty-framework.lock.json'
        self.invoke('pin', '--framework', self.old, '--lock', lock, '--capability', 'mcp-policy', '--contract', ART, '--override', 'custom UI')
        p = self.invoke('plan', '--framework', self.old, '--target', self.new, '--lock', lock)
        target = json.loads(p.stdout)['proposed_lock']
        self.assertEqual((target['version'], target['commit']), ('1.1.0', new_commit))
        self.assertEqual((target['capabilities'], target['overrides']), (['mcp-policy'], ['custom UI']))
        self.assertEqual(json.loads(lock.read_text())['version'], '1.0.0')
        self.invoke('plan', '--framework', self.new, '--target', self.old, '--lock', lock, expected=1, message='version mismatch')


if __name__ == '__main__':
    unittest.main()
