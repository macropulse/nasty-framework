#!/usr/bin/env python3
"""CI gate against the newest released ancestor, not a baseline chosen by a PR."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from framework import Invalid, VERSION, demand, git, manifest, version


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, default=Path('.'))
    args = p.parse_args()
    root = args.candidate.resolve()
    try:
        data = manifest(root)
        release = data['framework_version']
        head = git(root, 'rev-parse', 'HEAD')
        pr_base = os.getenv('PR_BASE') or head
        demand(re.fullmatch(r'[0-9a-f]{40}', pr_base), 'invalid PR baseline commit')
        git(root, 'merge-base', '--is-ancestor', pr_base, head)
        tag_ref = os.getenv('GITHUB_REF', '')
        if tag_ref.startswith('refs/tags/'):
            demand(tag_ref == 'refs/tags/v' + release, 'release tag and framework version disagree')
            demand(git(root, 'rev-parse', '--verify', tag_ref + '^{commit}') == head, 'release tag and checked commit disagree')
        prior = []
        for tag in git(root, 'tag', '--merged', pr_base, '--list', 'v*').splitlines():
            if not re.fullmatch('v' + VERSION, tag):
                continue
            tagged = git(root, 'rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}')
            if tagged != head or pr_base != head:
                prior.append(tag)
            else:
                demand(tag == 'v' + release, 'checkout version disagrees with a release tag on HEAD')
        if not prior:
            demand(release == '1.0.0' and data['compatibility_base'] is None,
                   'only the initial 1.0.0 baseline may run without a released ancestor')
            print('Initial 1.0.0 baseline; no previous release to compare.')
            return 0
        base_tag = max(prior, key=lambda tag: version(tag[1:]))
        demand(data['compatibility_base'] == base_tag[1:], f'compatibility_base must match newest released ancestor: {base_tag}')
        with tempfile.TemporaryDirectory(prefix='nasty-baseline-') as directory:
            path = Path(directory) / 'released'
            git(root, 'worktree', 'add', '--detach', str(path), 'refs/tags/' + base_tag)
            try:
                return subprocess.run([sys.executable, '-B', str(root / 'scripts/framework.py'),
                                       'compare', '--base', str(path), '--candidate', str(root)],
                                      check=False, timeout=90).returncode
            finally:
                git(root, 'worktree', 'remove', str(path))
    except (Invalid, ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
