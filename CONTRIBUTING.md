# Contributing

Contributions are welcome. Keep changes focused and preserve the framework's contract-first, vendor-neutral character.

## Before you open a pull request

- Use synthetic data only. Never add real tenant, patient, customer, employee or infrastructure details, screenshots, hostnames, tokens or credentials.
- Do not edit a published schema in place. Preserve its contract ID and historical fixtures; add a new versioned contract ID alongside it when behavior changes.
- Keep `SKILL.md`, `contracts.json`, and `CHANGELOG.md` aligned on the release version. Patch versions cover non-contract issues; compatible additions bump the minor version. Set `compatibility_base` to the latest released version.
- Update both the authoring source and generated example files when changing an example. Examples are illustrative, not normative; `references/` and schemas are normative.
- Run the validation checks below before requesting review.

## Maintainer checks

```sh
python3 -m pip install -r requirements-compat.txt
python3 -B scripts/framework.py validate
python3 -B scripts/framework.py compare --base /path/to/baseline --candidate .
python3 -B -m unittest discover -s tests
python3 -B scripts/check_package.py
python3 -B scripts/test_package.py
```

`denial-evidence-example.v1` is intentionally tied to the shipped synthetic example, not a universal authorization API schema.

## Release rules

- Publish `vX.Y.Z` only from the checked commit. Never move or reuse release tags.
- Never edit a published schema in place (JSON formatting alone may change); preserve its ID and historical fixtures and add a new versioned contract ID alongside it.
- Keep release notes in `CHANGELOG.md` and verify the offline example assets before attaching them to a release.

## Consumer pinning reference

Consumer projects can pin a framework release and verify it in CI:

```sh
# Run from the consumer repo. FRAMEWORK points to the released checkout.
python3 "$FRAMEWORK/scripts/framework.py" pin --framework "$FRAMEWORK" \
  --capability storage-artifacts --contract artifact-envelope.v1
python3 "$FRAMEWORK/scripts/framework.py" check --framework "$FRAMEWORK"
```

To upgrade, check out the currently pinned and target releases separately, then run `plan` from the target checkout:

```sh
python3 "$TARGET/scripts/framework.py" plan --framework "$FRAMEWORK" --target "$TARGET"
```

`pin` never overwrites an existing lock. `check` rejects a dirty checkout, a missing or moved tag, a mismatched commit, or unknown capabilities/contracts. Pin/check require Python 3.9+ and Git; `compare`/`plan` also need `requirements-compat.txt`. Pin the full commit in consumer CI and keep each release checkout clean and detached.
