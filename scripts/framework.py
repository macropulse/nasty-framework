#!/usr/bin/env python3
"""Pin a release, validate a consumer lock, or compare two local snapshots."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

REPOSITORY = 'https://github.com/macropulse/nasty-framework'
VERSION = r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)'
NAME = r'[a-z][a-z0-9-]*'
CONTRACT = NAME + r'\.v[1-9]\d*'


class Invalid(ValueError):
    pass


def demand(condition, message):
    if not condition:
        raise Invalid(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        demand(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)


def tokens(values, pattern, name):
    demand(isinstance(values, list) and all(isinstance(v, str) and re.fullmatch(pattern, v) for v in values), f'invalid {name}')
    demand(len(set(values)) == len(values), f'duplicate {name}')
    return set(values)


def version(value):
    demand(isinstance(value, str) and re.fullmatch(VERSION, value), f'invalid release version: {value!r}')
    return tuple(map(int, value.split('.')))


def confined(root, name):
    demand(isinstance(name, str) and '\\' not in name, f'unsafe path: {name!r}')
    rel = PurePosixPath(name)
    demand(not rel.is_absolute() and rel.parts and '..' not in rel.parts and rel.as_posix() == name,
           f'unsafe path: {name!r}')
    path = root.joinpath(*rel.parts)
    demand(path.resolve() == path and path.is_file(), f'unsafe path or missing file: {name!r}')
    return path


def manifest(root):
    data = load(root / 'contracts.json')
    base_keys = {'format', 'framework_version', 'compatibility_base', 'capabilities', 'contracts'}
    optional_keys = {'capability_artifacts', 'shared_artifacts'}
    demand(isinstance(data, dict) and base_keys <= set(data) <= base_keys | optional_keys
           and type(data['format']) is int and data['format'] == 1, 'invalid contracts manifest')
    release = data['framework_version']
    current = version(release)
    base = data['compatibility_base']
    if base is not None:
        demand(version(base) < current, 'compatibility base must be older than the release')
    caps = tokens(data['capabilities'], NAME, 'capabilities')
    skill = (root / 'SKILL.md').read_text(encoding='utf-8').split('---', 2)
    demand(len(skill) == 3 and re.findall(r'^version: ([^\s]+)$', skill[1], re.M) == [release], 'SKILL.md version does not match contracts.json')
    notes = (root / 'CHANGELOG.md').read_text(encoding='utf-8')
    demand(re.search(r'^## ' + re.escape(release) + r'\s*$', notes, re.M), f'missing changelog entry for {release}')
    entries = data['contracts']
    demand(isinstance(entries, dict) and entries, 'missing contracts')
    tokens(list(entries), CONTRACT, 'contract IDs')
    for contract, entry in entries.items():
        demand(isinstance(entry, dict) and set(entry) == {'schema', 'fixtures'}, f'invalid contract entry: {contract}')
        confined(root, entry['schema'])
        demand(isinstance(entry['fixtures'], list) and entry['fixtures'], f'missing fixtures: {contract}')
        tokens(entry['fixtures'], r'[^\s]+', f'fixture paths for {contract}')
        for name in entry['fixtures']:
            confined(root, name)
    # Optional capability->artefact manifest (v1.6.0+). When present it must be
    # complete (every declared capability has an entry) and its paths must exist.
    if 'capability_artifacts' in data:
        art = data['capability_artifacts']
        demand(isinstance(art, dict), 'capability_artifacts must be an object')
        demand(set(art) == caps, 'capability_artifacts must cover exactly the declared capabilities')
        for cap, entry in art.items():
            demand(isinstance(entry, dict) and set(entry) == {'reference', 'contracts', 'templates'},
                   f'invalid capability_artifacts entry: {cap}')
            confined(root, entry['reference'])
            tokens(entry['contracts'], CONTRACT, f'contracts for {cap}')
            demand(set(entry['contracts']) <= set(entries), f'unknown contract in {cap}')
            for name in entry['templates']:
                path = root / name
                demand(path.exists(), f'missing template for {cap}: {name}')
        if 'shared_artifacts' in data:
            for name in data['shared_artifacts']:
                demand((root / name).exists(), f'missing shared artifact: {name}')
    return data


def git(root, *args):
    p = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, timeout=15)
    demand(p.returncode == 0, f'git {args[0]} failed in {root}: {p.stderr.strip()}')
    return p.stdout.strip()


def release_pin(root):
    demand(Path(git(root, 'rev-parse', '--show-toplevel')).resolve() == root, 'framework checkout must be the Git root')
    demand(not git(root, 'status', '--porcelain=v1', '--untracked-files=all'), 'framework checkout is not clean')
    origin = git(root, 'config', '--get', 'remote.origin.url').removesuffix('.git').rstrip('/')
    demand(origin.lower() in {REPOSITORY.lower(), 'git@github.com:macropulse/nasty-framework',
                             'ssh://git@github.com/macropulse/nasty-framework'},
           'framework origin must be the canonical GitHub repository')
    data = manifest(root)
    paths = ['SKILL.md', 'contracts.json', 'CHANGELOG.md']
    for entry in data['contracts'].values():
        paths.extend([entry['schema'], *entry['fixtures']])
    git(root, 'ls-files', '--error-unmatch', '--', *dict.fromkeys(paths))
    release = data['framework_version']
    commit = git(root, 'rev-parse', 'HEAD')
    tag = 'v' + release
    demand(git(root, 'rev-parse', '--verify', f'refs/tags/{tag}^{{commit}}') == commit, f'{tag} does not identify this commit')
    return data, {'format': 1, 'repository': REPOSITORY, 'version': release, 'commit': commit}


def adoption(data, cap, contracts, overrides):
    caps = tokens(cap, NAME, 'adopted capabilities')
    ids = tokens(contracts, CONTRACT, 'adopted contracts')
    demand(caps <= set(data['capabilities']), f'unknown capabilities: {sorted(caps - set(data["capabilities"]))}')
    demand(ids <= set(data['contracts']), f'unknown contracts: {sorted(ids - set(data["contracts"]))}')
    demand(isinstance(overrides, list) and all(isinstance(v, str) and v.strip() for v in overrides), 'invalid local overrides')
    return {'capabilities': cap, 'contracts': contracts, 'overrides': overrides}


def check_lock(path, pin, data):
    lock = load(path)
    demand(isinstance(lock, dict) and lock.keys() == pin.keys() | {'capabilities', 'contracts', 'overrides'}, 'invalid lockfile fields')
    for key, value in pin.items():
        demand(type(lock[key]) is type(value) and lock[key] == value, f'{key} mismatch: lock has {lock[key]!r}, checkout has {value!r}')
    return adoption(data, lock['capabilities'], lock['contracts'], lock['overrides'])


def validator(root, entry):
    # Import lazily: pin/check use only Python and Git. CI installs the pinned full validator.
    from jsonschema import Draft202012Validator, FormatChecker
    from referencing import Registry
    schema = load(confined(root, entry['schema']))
    formats = FormatChecker()
    demand('date-time' in formats.checkers, 'date-time validator missing; install requirements-compat.txt')
    Draft202012Validator.check_schema(schema)
    return schema, Draft202012Validator(schema, format_checker=formats, registry=Registry())


def validate_fixtures(root, names, checker, contract):
    for name in names:
        instance = load(confined(root, name))
        errors = list(checker.iter_errors(instance))
        demand(not errors, f'{contract}: invalid fixture {name}: {errors[0].message if errors else ""}')
    return len(names)


def validate_release(root, data):
    count = 0
    for key, entry in data['contracts'].items():
        _, checker = validator(root, entry)
        count += validate_fixtures(root, entry['fixtures'], checker, key)
    return count


def compare(base, old, candidate, new, *, direct):
    a, b = (version(x['framework_version']) for x in (old, new))
    demand(b > a, 'candidate version must be newer than the baseline')
    demand(b[0] == a[0], 'major upgrades require a separate migration and rollback process')
    if direct:
        demand(new['compatibility_base'] == old['framework_version'], 'compatibility_base must name the comparison baseline')
    previous, current = old['contracts'], new['contracts']
    dropped = previous.keys() - current.keys()
    demand(not dropped, f'removed contract: {sorted(dropped)}')
    removed = set(old['capabilities']) - set(new['capabilities'])
    demand(not removed, f'removed capability: {sorted(removed)}')
    caps = set(new['capabilities']) - set(old['capabilities'])
    new_ids = current.keys() - previous.keys()
    demand(not (caps or new_ids) or b[1] > a[1], 'new contracts or capabilities require a minor release')
    history = 0
    for key, entry in previous.items():
        old_schema, old_checker = validator(base, entry)
        new_schema, new_checker = validator(candidate, current[key])
        canonical = lambda schema: json.dumps(schema, sort_keys=True, separators=(',', ':'))
        demand(canonical(old_schema) == canonical(new_schema),
               f'changed schema under published ID: {key}; publish a new ID and keep the old reader contract')
        for name in entry['fixtures']:
            demand(name in current[key]['fixtures'], f'{key}: removed historical fixture {name}')
            demand(confined(base, name).read_bytes() == confined(candidate, name).read_bytes(), f'{key}: changed historical fixture {name}')
        history += validate_fixtures(base, entry['fixtures'], new_checker, key)
        validate_fixtures(candidate, current[key]['fixtures'], old_checker, key)
    return {'baseline': old['framework_version'], 'target': new['framework_version'],
            'historical_fixtures': history, 'candidate_fixtures': validate_release(candidate, new),
            'new_capabilities': sorted(caps), 'new_contracts': sorted(new_ids)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    for command in ('pin', 'check', 'plan'):
        sub = subs.add_parser(command)
        sub.add_argument('--framework', type=Path, required=True)
        sub.add_argument('--lock', type=Path, default=Path('nasty-framework.lock.json'))
        if command == 'pin':
            for name in ('capability', 'contract', 'override'):
                sub.add_argument('--' + name, action='append', default=None)
        elif command == 'plan':
            sub.add_argument('--target', type=Path, required=True)
    sub = subs.add_parser('compare')
    sub.add_argument('--base', type=Path, required=True)
    sub.add_argument('--candidate', type=Path, default=Path('.'))
    subs.add_parser('validate').add_argument('--candidate', type=Path, default=Path('.'))
    args = parser.parse_args()
    try:
        if args.command in ('compare', 'validate'):
            candidate = args.candidate.resolve()
            new = manifest(candidate)
            if args.command == 'validate':
                print(f'Validated {new["framework_version"]}: {validate_release(candidate, new)} fixtures')
            else:
                base = args.base.resolve()
                result = compare(base, manifest(base), candidate, new, direct=True)
                print(f'Compatible {result["baseline"]} → {result["target"]}: validated {result["historical_fixtures"]} historical fixtures; {result["candidate_fixtures"]} candidate fixtures')
            return 0
        root = args.framework.resolve()
        data, pin = release_pin(root)
        if args.command == 'pin':
            demand(not args.lock.exists() and not args.lock.is_symlink(), f'lockfile already exists: {args.lock}')
            fields = adoption(data, args.capability if args.capability is not None else data['capabilities'],
                              args.contract if args.contract is not None else list(data['contracts']), args.override or [])
            with args.lock.open('x', encoding='utf-8') as handle:
                json.dump({**pin, **fields}, handle, indent=2)
                handle.write('\n')
            print(f'Pinned {pin["version"]} at {pin["commit"]}')
        else:
            fields = check_lock(args.lock, pin, data)
            if args.command == 'check':
                print(f'Lock matches {pin["version"]} at {pin["commit"]}')
            else:
                target = args.target.resolve()
                new, target_pin = release_pin(target)
                report = compare(root, data, target, new, direct=False)
                adoption(new, fields['capabilities'], fields['contracts'], fields['overrides'])
                print(json.dumps({**report, 'proposed_lock': {**target_pin, **fields}}, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError, ImportError, subprocess.SubprocessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    except Exception as exc:
        # The full validator uses its own exception hierarchy (e.g. invalid schema or missing refs).
        if exc.__class__.__module__.startswith(('jsonschema', 'referencing')):
            print(f'ERROR: schema validation: {exc}', file=sys.stderr)
            return 1
        raise


if __name__ == '__main__':
    sys.exit(main())
