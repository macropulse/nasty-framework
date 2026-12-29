# Release notes

## 1.8.0

- Add the optional `ai-prose-gate` capability: a deterministic, offline publishing gate for agent-written Markdown copy. It flags stock AI-ism constructions (the 「不是…而是…」「不僅…更…」「總而言之」 family and their English equivalents), em dash density (plus any em dash in a heading), and repeated section skeletons: adjacent sections may not share a skeleton, and three or more sections may not use one skeleton throughout.
- Add `templates/ai-prose-patterns.json` (the editable pattern pack and density limits), `scripts/ai_prose_gate.py` (stdlib-only gate, exit 0/1/2) and the `ai-prose-report.v1` contract with schema and two synthetic report fixtures (violating and clean).
- `SKILL.md` procedure step 4 and the package map point at the gate for Markdown deliverables.
- Add the optional `design-defaults` capability: shape and radius, spacing, alignment, hierarchy, colour and decoration, and product-identity defaults for a new surface (size-stepped concentric radii, the 4/8/12/16/24/32/48px spacing scale with intra-group smaller than inter-group, uniform icon metrics, one focal point per region, no blanket bold, no default blue-purple gradient or glow, no colour chip behind every icon, no card-inside-card, soft shadows, non-colour state signals, realistic content), plus the mandatory desktop/tablet/phone screenshot check before handover, with a copyable checklist in `templates/design-defaults-checklist.md`.

## 1.7.0

- Set `compatibility_base` to `1.6.0` (it was left at `1.5.2` when v1.6.0 shipped), fixing the Compatibility CI gate that compares against the newest released ancestor.
- Add `references/retrofit-existing-app.md`: first-pass adoption failure catalogue and normative rules for retrofitting the shell onto existing applications (menu completeness per tier, folded right-edge rail as the collapsed state, composer frame with in-box send, shell stacking ladder, legacy CSS audit, eager first pages plus visible media failure states), with a one-shot adoption checklist.
- Add `templates/retrofit-invariants.spec.ts`: executable geometry invariants for the retrofit rules (flush menu offset at three tiers, shell scroll containment, folded strip geometry, in-box send, stacking hit-tests, asset failure notice).

## 1.6.0

- Add two optional capabilities, `explicit-context` and `episode-timeline`, with reference chapters, JSON schemas (`context-chip.v1`, `timeline-event.v1`) and synthetic fixtures. Products adopt them per business need; they are not forced onto every consumer.
- `explicit-context` specifies the framed composer with removable context chips, the pending-slot context bus (a context pushed while the composer host is unmounted lands exactly once on next mount), and the signals-vs-episodes separation rule.
- `episode-timeline` specifies the ordered event projection with at most "add as context" and "open" per row and a fixed status vocabulary.
- Extend `workbench-ux` with the agent-console section rule (sections live in the rail header, never a stacked second strip), the compact mobile/tablet control recipe, and the live-tail scroll / read-receipt behaviour as checkable invariants.
- Add a `capability_artifacts` manifest to `contracts.json` (capability → reference/contracts/templates) plus `shared_artifacts`; `scripts/gen_capability_index.py` injects a generated artefact header into every referenced chapter and writes a root `INDEX.md`; `check_package.py` now fails on orphan templates, header drift and unresolved schema back-links.

## 1.5.2

- Add two real product screenshots to the public README as showcases.
- Keep the synthetic Property AI and Clinic Referrals examples as the normative reference workbenches.

## 1.5.1

- Add MIT license, security policy, contribution guide and local-artifact ignores for public distribution.
- Replace internal showcase screenshots with synthetic reference-example screenshots and remove internal host, workspace and account data.
- Rewrite the quick start around plain-language agent prompts; maintainer commands now live in CONTRIBUTING.md.
- Clarify that named harnesses in worked examples are illustrative candidate stacks.
- Treat the first public snapshot as the v1.5.1 baseline with no released ancestor.

## 1.5.0

- Require architecture tabs to include a labelled architecture diagram naming clients, API, database, file storage, agent harness/runtime, tool gateway and model-provider boundary with read/write and trust-boundary direction.
- Add an interview progress cue to the startup wizard so the owner sees a rough question count and remaining estimate on every turn.
- Update the Property AI and Clinic Referrals proposal examples with concrete recommended-stack diagrams: React + TypeScript, FastAPI, PostgreSQL 16, encrypted object storage, a named agent runtime harness and an approved model-provider boundary.

## 1.4.0

- Adopt explicit design-review filenames: `<slug>-proposal-vNN.html` and `<slug>-mockup-vNN.html`, and update the Property AI example links.
- Rename the customer-support fixture pack to `templates/fixtures/customer-support/` and replace the opaque Case 1042 label with Customer Support Case while keeping machine fixture IDs stable and preserving the original v1.3.0 fixture paths as immutable compatibility copies.
- Add a domain-diverse Clinic Referrals design-review example and an examples index with anti-overfitting guidance.
- Generalize the package tests to verify both English proposal/mockup pairs and the examples index.

## 1.3.0

- Guide owners through discovery, brief confirmation and separate design and implementation decisions.
- Add proposal and plan templates with one source for phase status, task dependencies and acceptance evidence.

- After brief confirmation, deliver a tabbed HTML proposal with integrated tracking and a matching interactive mockup. Include a synthetic Property AI example and a fixture parity check.

## 1.2.0

- Define the 3-tier responsive shell across phone (`< 600px` hamburger sidebar, tab pill + sheet, bottom drawer with keyboard lifting), tablet/foldable (`600–1023px` hamburger sidebar, horizontal tabs strip, right-edge rail + width-capped dock), and desktop (`>= 1024px`).
- Specify `100dvh` viewport containment and container-local transcript scrolling so opening or streaming in the Agent Terminal never scrolls the top bar or tabs strip out of view.
- Consolidate Agent Terminal chrome to one non-wrapping header row, embed workspace/environment scope controls inside the composer input box, remove duplicate open-terminal buttons from the tabs strip, and group the model picker by provider and routing tier.
- Require external runtime configurations to explicitly declare every dispatched agent/worker identifier and pin operator provider allow-lists and default models ahead of built-in defaults. No schema changes.

## 1.1.1

- Make the desktop Agent Terminal → mobile bottom drawer behavior explicit in the skill and its acceptance checks. No schema changes.
- Document canonical checkout discovery without duplicating the skill.

## 1.1.0

- Add consumer lockfiles, read-only upgrade plans, and GitHub Actions compatibility checks.
- Keep all four published v1 contracts and six historical validation fixtures intact.
- No application code or stored data migration is needed to adopt the tooling.

## 1.0.0

- Initial portable skill, reference contracts, synthetic workbench fixtures, and offline package checker.
- Baseline contract IDs: `artifact-envelope.v1`, `file-event.v1`, `trusted-binding.v1`, and `denial-evidence-example.v1`.
- The denial-evidence schema is specific to the shipped example. This baseline does not claim live runtime or adapter compatibility.
