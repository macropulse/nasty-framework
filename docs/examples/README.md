# Examples and reference fixtures

These are **illustrative references**, not product templates. Use them to understand the expected format, depth, fidelity, and contract behavior. Extract the user's own domain entities, roles, approvals, workflows, terminology, navigation, and visual language before designing. Do not reuse an example's domain vocabulary, records, feature list, or screen structure unless the user confirms they match the product.

| Reference | Domain | Demonstrates | Do not copy |
|---|---|---|---|
| [Property AI](property-ai/README.md) | Family rental management (Hong Kong) | Full design-review pair: eight-tab proposal, interactive workbench with folded AI rail and mobile drag drawer, phase progress, task tracker | Property/unit/lease/rent terminology, owner allocation modules, sample records |
| [Clinic Referrals](clinic-referrals/README.md) | Outpatient referral coordination | A second design-review pair in a non-financial, privacy-sensitive domain: task-focused navigation, triage states, appointment scheduling, missing-information loop | Clinical content, triage vocabulary, appointment model, or patient record fields |
| [Customer Support fixtures](../../templates/fixtures/customer-support/README.md) | Customer support backend contracts | Synthetic workspace data for stable IDs, versions, artifacts, delegated runs, replay parity, denial evidence, and audit redaction | Customer-support domain logic or records; these are fixture data, not a design example |

> Immutable v1.3.0 fixture paths remain under `templates/case-workbench/` for release compatibility. The readable copy under `templates/fixtures/customer-support/` is the current fixture reference; do not edit the historical copy.

## Precedence

1. `references/` and `templates/schema/` are normative.
2. `docs/examples/` demonstrates expected design form and quality; adapt to the actual brief.
3. `templates/fixtures/` demonstrates contract data shapes and test evidence; it is not an application runtime or starter project.
4. `scripts/test_package.py` verifies the shipped examples and fixtures remain internally consistent, but offline fixture checks are not live end-to-end evidence.

## Choosing an example to study

- For the full proposal + mockup deliverable: start with **Property AI**; compare with **Clinic Referrals** to see domain-specific navigation, tone, palette, and workflows.
- For authorization, versioning, delegation, replay, and denial contracts: read the **Customer Support fixtures** together with `references/acceptance.md`.
