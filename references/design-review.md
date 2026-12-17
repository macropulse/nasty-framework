# Design review: two offline HTML files

Use after the [brief checkpoint](startup-wizard.md). Respect explicit alternatives, existing approved
scope and project paths. Read the [examples index](../docs/examples/README.md) and compare Property AI
with Clinic Referrals for format, depth and fidelity—not branding or domain content. Extract the
owner's entities, roles, approvals and workflows first; never copy an example's vocabulary, modules,
records or navigation unless the brief confirms they fit. Use the owner's language and terms. For an
existing product, match its actual shell and describe what remains, changes or migrates. For a new
product, choose navigation, density, typography and conventions for its operators. Do not reskin an
unrelated app.

The [customer-support fixtures](../templates/fixtures/customer-support/README.md) are the separate
backend-contract reference for binding, storage, delegation, replay and denial evidence. They are not
a design template. Examples are illustrative; the reference contracts and schemas remain
normative.

## Delivery contract

- `docs/plans/<slug>-proposal-vNN.html#review` — a self-contained decision document opening on the review
  tab. The fragment is a browser target, not part of the filename. Make every tab addressable.
- `docs/mockups/<slug>-mockup-vNN.html` — the same interactive workbench, usable by itself. Embed its
  actual HTML in the proposal (for example, escaped `srcdoc`), not a screenshot, live URL or file link.
- Each file must still work alone after download, with the network disabled. Inline required assets,
  scripts, data and styles. No trackers, credentials, customer data, internal URLs or machine paths.
  Do not publish, install dependencies, connect accounts or write to an external system.
- Keep authoring inputs separate. Do not give the reviewer a third progress page, task file or
  helper bundle by default. If a renderer creates intermediate HTML, use a temporary build directory.
  Retain the two paths across revisions unless versioning or the owner requires a new pair.

## Proposal information architecture

Use these eight review tabs by default. Adapt labels and domain content; do not invent a financial
module for a non-financial app. Lead with the owner's decision, not a technology inventory.

| Tab | Reviewer should be able to… |
|---|---|
| Review | Recognise the problem, approved brief versus proposals, first release, non-goals, example exception, options, cost assumptions and next decision. Jump directly to the working example. |
| Interactive workbench | Use the full mockup inline, expand it, switch phone/tablet/desktop widths without resetting state, and follow short walkthroughs with expected changes. |
| Functional specification | Map every major view to records, navigation, primary actions, alternate paths, side effects and what remains to be built. |
| Domain rules | Check the source of truth, conflicting evidence, lifecycle, exceptions and worked examples against the same sample records. |
| Architecture & access | Include a labelled architecture diagram showing clients, application API, database (named), file storage, agent harness/runtime (named or an explicit vendor-neutral choice), tool gateway/approvals, and model/provider boundary with read/write direction and trust boundary. Trace vetoes, actor/tool scope, data handling, failure recovery, migration, cost drivers and alternatives. Separate framework obligations from product logic. |
| Acceptance & decisions | Map stable requirement IDs to positive, negative and recovery tests and linked tasks. Show open decisions, owner, constraints and fallback. |
| Phase progress | Show completion counts, gates, blockers, rollback and expandable work by phase. Distinguish review milestones from implementation. |
| Task tracker | Search and filter by ID, requirement, stage, status and owner. Expand for prerequisites, acceptance, evidence required vs received, dated notes and links to dependencies. |

Every architecture tab needs at least one readable diagram. Name the recommended database, storage, application service, agent harness/runtime, tool gateway and model-provider boundary, and mark which arrows are reads, writes or approvals. If choices are not approved, label them as candidate recommendations with trade-offs. Do not provide only prose or an unlabelled flow.

Use the [proposal outline](../templates/proposal.md), [role matrix](../templates/role-tool-matrix.md)
and one [task source](../templates/plan.md). Where available, use the project's report or plan-progress
renderer; otherwise render the same views locally. Derive counts, dependencies and status from
that one source. Validate unique IDs, known prerequisites, acyclic dependencies and requirement
coverage. Avoid double-counting approval gates waiting on dependencies. Never mark design,
implementation or acceptance complete merely because a mock screen exists. Snapshot trackers
must explain how to update the source. Never imply edits persist if they do not.

## Mockup fidelity

1. Inventory the first-release screens before drawing. Represent the actual navigation, current
   workspace and scope, lists, details, forms, confirmation, history, assistant and evidence. Label
   deferred features and simulations. Avoid decorative inactive controls or a single showcase page.
2. Use a shared synthetic model. A change must propagate to affected summaries, lists, details,
   reports and assistant answers, not just show a toast. Include reset and clear data-lifetime labels.
3. Implement a complete normal path, an ambiguous or rejected path with no forbidden mutation,
   and a recovery path. Show relevant empty, pending, failed and permission-limited states. Explain
   fake integrations; keep sends, external writes and paid calls unavailable.
4. Apply the [workbench contract](workbench-ux.md): desktop dock, tablet rail, phone drawer,
   accessible navigation, contained scrolling and preserved drafts. Resizing is not proof of real
   cross-device resume. State what is simulated and list any fidelity gaps.

## Before handing over

Open both files offline in a real browser. Inspect desktop and phone screenshots. Check each tab,
including direct review entry, stage expansion, task filters and dependency links. Exercise the
standalone and embedded workflows; compare their initial data and resulting state. Check desktop,
tablet and narrow phone widths for clipping, scroll traps and console errors. Recompute totals from
fixtures. Avoid top-level history writes inside an embedded `about:srcdoc` frame. Fix and retest
failures; disclose any unverified path. Report mockup checks separately from application acceptance.
Return to the [proposal checkpoint](startup-wizard.md); do not start the application.
