<div align="center">

# Nasty Framework

**Focus on your business logic. Let the framework handle the *nasty* parts of building an agent-powered workbench.**

*A portable, vendor-neutral design contract, reference architecture, spatial wireframe spec, and acceptance test suite for AI workspaces and portals.*

[Start with `SKILL.md`](SKILL.md) · [Workbench UX Contract](references/workbench-ux.md) · [3-Tier Wireframes](templates/wireframes/shell-3tier.html) · [Playwright UI Invariants](templates/ui-invariants.spec.ts) · [Release Notes](CHANGELOG.md)

</div>

---

## Start with a conversation

Load [the skill](SKILL.md) in your coding agent and try:

> Start the Nasty Framework wizard. Our reviewers compare applications against policy and draft decisions. Help me decide what the agent should do and what stays with a human.

The agent reads your project and the framework guidelines, then walks through one real job with you.
After you confirm the brief, review two offline HTML files:

1. A **tabbed proposal** with the product design, workflows, trade-offs, acceptance criteria,
   embedded mockup, phase progress and searchable task tracker. No separate tracker page.
2. A **standalone interactive mockup** of the same system, with linked screens, realistic sample
   records and responsive layouts designed for your domain.

Try the [Property AI proposal](docs/examples/property-ai/property-ai-proposal-v02.html#review) and
[standalone mockup](docs/examples/property-ai/property-ai-mockup-v02.html). Compare the non-financial
[Clinic Referrals proposal](docs/examples/clinic-referrals/clinic-referrals-proposal-v01.html#review)
and [mockup](docs/examples/clinic-referrals/clinic-referrals-mockup-v01.html). Download them and open
locally if the repository viewer shows source. See the [examples index](docs/examples/README.md) for
what each reference demonstrates and what not to copy. The tracker starts as a draft. Design review
is not permission to implement.
Bring an existing brief or resume where you stopped. No separate wizard app or planning plugin required.
[See the interview and review steps →](references/startup-wizard.md)

## Why Nasty Framework?

Building an AI-assisted portal or workbench looks easy until you ship past a chat box. The hard work isn't calling an LLM — it's everything around it: **multi-tenant authority boundaries, versioned workspace files, typed artifacts, delegated sub-agents that can't escalate privileges, disconnect-safe streaming & replay, approval-bound tool calls, and a responsive UI that doesn't break on desktop, foldables, or phones.**

**Nasty Framework** captures those hard-won contracts once — as versioned Markdown specs, JSON schemas, synthetic fixtures, visual wireframes, and executable checks — so every new agent product starts on solid ground and spends its time on **domain features**, not re-inventing workbench plumbing.

> **Note:** This repository is a canonical skill and contract package (docs, schemas, wireframes, fixtures, and validators). It does not ship an application runtime, UI kit, or MCP server. Its core contracts (`SKILL.md`, `references/`, `templates/`) are vendor-neutral; worked examples may show an illustrative candidate stack.

---

## What are the *"nasty"* problems it solves?

| Problem area | What goes wrong without a contract | What Nasty Framework locks down |
|---|---|---|
| **Authority & isolation** | "Most recent workspace" fallbacks, prompt-injected scope, cross-tenant leaks | Signed request bindings (`tenant`, `actor`, `workspace`, `role`, `ceiling`) that fail closed — [workspaces & access](references/workspaces-and-access.md) |
| **Files & typed artifacts** | Silent overwrites, broken renames, untyped JSON blobs, blank error states | Stable `file_id`, immutable `version_id`, schema-pinned artifact envelopes, explicit `unavailable`/`partial` states — [storage & artifacts](references/storage-and-artifacts.md) |
| **Runs, delegation & replay** | Closed tabs kill runs, replay re-executes tools, child agents widen permissions | Disconnect ≠ cancel, live/replay share one projection, strict child tool subsets & budgets — [runtime & delegation](references/runtime-and-delegation.md) |
| **Tools & approvals** | Agents approve their own mutations or mutate arguments after approval | Single typed registry, `TOOL_NOT_FOUND` for hidden tools, approval bound to `arguments_hash` — [MCP & policy](references/mcp-and-policy.md) |
| **Workbench UI & mobile UX** | Colliding buttons on phones/foldables, duplicate headers, focus-stealing auto-opens, broken board scroll | Three regions (`nav` / `canvas` / `rail`), two tab stores, 3-tier responsive shell (`<600px` drawer, `600–1023px` rail, `>=1024px` dock), hard spatial budgets & Playwright invariants — [workbench UX](references/workbench-ux.md) |
| **Agent context & episode triage** | Chat with no way to point the agent at an episode, or a filter bar that hides the feed; alerts duplicated inside the agent console | Framed composer with removable context chips and a pending-slot bus; episode timeline with add-as-context — [explicit context](references/explicit-context.md) · [episode timeline](references/episode-timeline.md) |

---

## Real product showcases

These are real products built with the Nasty Framework. They use the same workspace-scoped shell and assistant interaction contracts as the reference examples below.

### Foxly Invest — financial research and portfolio workbench

Market, macro and industry-chain research with a persistent, scope-aware AI research terminal.

![Foxly Invest workbench](docs/showcase/foxly-invest.png)

### CodexBazi — consumer metaphysics analysis portal

Structured BaZi chart analysis with a docked AI interpretation terminal and mobile pull-to-snap assistant drawer.

![CodexBazi workbench](docs/showcase/codex-bazi.png)

---

## Reference examples: synthetic workbenches

Two complete reference examples ship with offline proposals and interactive mockups. Both use synthetic records only — no real tenants, patients, credentials or infrastructure data.

### Property AI — rental property management

A family property manager's monthly review: rent reconciliation, lease deadlines, document analysis and a workspace-scoped assistant.

![Property AI reference workbench](docs/showcase/property-ai.png)

### Clinic Referrals — outpatient referral coordination

A clinic coordinator's referral queue: triage, missing-information tracking, scheduling and an assistant that proposes rather than decides.

![Clinic Referrals reference workbench](docs/showcase/clinic-referrals.png)

These examples are illustrative, not normative. See the [examples index](docs/examples/README.md) for what each demonstrates and what not to copy.

---

## Package Map

| Path | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Entry point: 12 non-negotiables, 4-step adoption procedure, role/tool summary |
| [`references/workspaces-and-access.md`](references/workspaces-and-access.md) | Ownership, signed bindings, roles, revocable grants, publication |
| [`references/storage-and-artifacts.md`](references/storage-and-artifacts.md) | Paths, immutable versions, write protocol, typed artifacts, events, quotas |
| [`references/runtime-and-delegation.md`](references/runtime-and-delegation.md) | Run state machine, worker manifests, budgets, reconnect & replay |
| [`references/mcp-and-policy.md`](references/mcp-and-policy.md) | Tool registry, discovery, invocation, argument-bound approvals, audit |
| [`references/workbench-ux.md`](references/workbench-ux.md) | Three regions, dual tab stores, focus safety, 3-tier responsive shell, spatial budgets |
| [`references/explicit-context.md`](references/explicit-context.md) | Optional `explicit-context`: framed composer, context chips, pending-slot bus, signals vs episodes |
| [`references/episode-timeline.md`](references/episode-timeline.md) | Optional `episode-timeline`: ordered event projection, add-as-context/open, fixed status vocabulary |
| [`references/ai-prose-gate.md`](references/ai-prose-gate.md) | Optional `ai-prose-gate`: deterministic publishing gate for agent-written Markdown copy |
| [`references/design-defaults.md`](references/design-defaults.md) | Optional `design-defaults`: visual defaults for a new surface and the desktop/tablet/phone checklist before handover |
| [`references/context-and-extensions.md`](references/context-and-extensions.md) | Memory, runtime skills, recipes, blueprints, gated extras |
| [`references/acceptance.md`](references/acceptance.md) | Vertical slice, role/tool matrix, QA and portability checklists |
| [`templates/wireframes/shell-3tier.html`](templates/wireframes/shell-3tier.html) | Self-contained 3-tier annotated wireframe reference (Desktop / Foldable / Phone) |
| [`templates/ui-invariants.spec.ts`](templates/ui-invariants.spec.ts) | Drop-in Playwright geometry-invariant suite (collisions, alignment, icon parity, scroll) |
| [`templates/`](templates/README.md) | Copyable schemas, worker manifests, synthetic case fixtures, evidence sheet |

---

## Quick Start

Use this repository as an agent skill: point your coding agent at [`SKILL.md`](SKILL.md), then ask in plain language. No CLI setup or separate wizard app is required for the design review.

**Design a new product**

> Use the Nasty Framework skill. Interview me about the product one decision at a time, tell me roughly how many questions remain, then produce the tabbed proposal and interactive mockup after I confirm the brief.

**Apply it to an existing repository**

> Use Nasty Framework to review this repository's agent workspace design. Read the existing implementation, identify gaps against the contracts, and propose the smallest compliant change set before editing code.

**Resume an earlier design**

> Resume our Nasty Framework design review from the existing proposal. Confirm what changed and continue from the next open decision.

The agent handles discovery, proposal and mockup generation, validation and release checks. Maintainer commands, release rules and consumer pinning details live in [CONTRIBUTING.md](CONTRIBUTING.md).

---

## Maintain the Framework

Framework changes belong in `SKILL.md`, `contracts.json`, `CHANGELOG.md` and the versioned references/templates. See [CONTRIBUTING.md](CONTRIBUTING.md) for the maintainer validation commands and release rules, and [CHANGELOG.md](CHANGELOG.md) for release history.

---

## License

MIT — see [LICENSE](LICENSE).
