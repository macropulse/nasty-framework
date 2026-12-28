# Templates

Copy these files into a product repository and replace the synthetic values. They are examples of
the contracts in [`../references/`](../references/), not a runtime and not a starter project.

| File | Use |
|---|---|
| [`role-tool-matrix.md`](role-tool-matrix.md) | Workspace roles × actions, roles × tool effects, worker × tools, fill-in rows |
| [`worker-manifest.coordinator.json`](worker-manifest.coordinator.json) | Root worker: may delegate, three case tools, one bounded child |
| [`worker-manifest.policy-lookup.json`](worker-manifest.policy-lookup.json) | Leaf worker: one read-only tool, `may_delegate = false` |
| [`schema/artifact-envelope.schema.json`](schema/artifact-envelope.schema.json) | Version 1 typed artifact envelope |
| [`schema/file-event.schema.json`](schema/file-event.schema.json) | Version 1 workspace file change event |
| [`schema/trusted-binding.schema.json`](schema/trusted-binding.schema.json) | Version 1 trusted binding record (synthetic, never a credential) |
| [`schema/denial-evidence.schema.json`](schema/denial-evidence.schema.json) | Version 1 cross-workspace denial evidence: attempts, null results, scoped state hashes, redacted audit rows |
| [`acceptance-evidence.md`](acceptance-evidence.md) | Evidence sheet for a vertical-slice run: fixture vs live boundary, checks, gaps |
| [`wireframes/shell-3tier.html`](wireframes/shell-3tier.html) | Annotated three-tier spatial wireframe reference (desktop `1440×900`, foldable `700×840`, phone `390×844`) |
| [`ui-invariants.spec.ts`](ui-invariants.spec.ts) | Drop-in Playwright geometry-invariant test template (collisions, gutter alignment, icon parity, mobile toolbar height, horizontal scroll, workspace purity) |
| [`retrofit-invariants.spec.ts`](retrofit-invariants.spec.ts) | Drop-in Playwright geometry invariants for retrofitting onto existing apps (flush menu offset per tier, shell scroll containment, folded rail strip, in-box send, stacking hit-tests, asset failure notice) |
| [`fixtures/customer-support/`](fixtures/customer-support/README.md) | Synthetic case: binding, note, ticket CSV, table artifact, child result, denial evidence, file events, fixture manifest, live/replay reference |

## Planning a product

Use the [startup wizard](../references/startup-wizard.md) to turn a real workflow into a
[two-file design review](../references/design-review.md). Use the [proposal](proposal.md) and
[numbered plan](plan.md) as sources for the proposal tabs and integrated tracker. Deliver the
proposal and the same interactive mockup separately, not a third tracker. Replace the example throughout;
keep the decisions and task status in the consumer project, not this package.

## Rules for adapting

1. Keep the field names and failure codes from the references. Renaming `workspace_id` to
   `wsId`, or `VERSION_CONFLICT` to `STALE_WRITE`, breaks the cross-document checks and the
   checker.
2. Replace every value marked synthetic: tenant, workspace, actor, ticket, case, timestamps,
   hashes, and free text. Regenerate the manifest after changing fixture bytes.
3. Keep the child tool list a **strict** subset of the coordinator's: an equal or wider ceiling is
   `CEILING_EXCEEDED`. The checker verifies the strict subset and the depth.
4. Keep artifact `schema_version` an integer pinned per type. An unknown value must degrade to
   text plus download, never execute.
5. Do not add a payload field that carries a credential, a token, a private key, or an inline
   script. Artifacts are data.
6. Version a schema change in the schema file and in its example; never mutate a `final` artifact
   in place.
7. Keep the binding and denial fixtures synthetic. `binding.json` records an issuer, expiry, mode,
   role, and ceiling so the shape is reviewable; it must never contain a real credential, a
   signature, or a token. `denial-audit.json` records redacted arguments and typed
   `[REDACTED:body:N]` markers, never a note or reply body.

Verify after editing, from the package root:

```bash
python3 scripts/check_package.py
python3 scripts/test_package.py
```

Contract map: [storage and artifacts](../references/storage-and-artifacts.md) §6 and §8,
[runtime and delegation](../references/runtime-and-delegation.md) §4,
[MCP and tool policy](../references/mcp-and-policy.md) §1.
