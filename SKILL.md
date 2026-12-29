---
name: nasty-framework
description: "Use when designing an agent workspace or workbench."
version: 1.8.0
license: MIT
---

# Nasty Framework

A design contract for an agent workbench: workspaces, files, typed artifacts, runs, delegated
workers, tools, and the UI that shows them. It is written as behavior to implement and test, not
as evidence that any product implements it, and it names no vendor, model, or provider.

Use it when you are:

- designing a product where an agent reads and writes files beside a user;
- adding delegation, tool policy, or reconnect/replay to an existing chat surface;
- reviewing a workspace design for authority leaks, silent data loss, or unstable identities;
- porting a workbench pattern to a second domain or a different agent runtime.

Do not use it as a UI kit, a model prompt, or a deployment guide. It contains no application code
and no runnable starter.

For an existing project, resolve its `nasty-framework.lock.json` and use that exact release before
applying the contracts below. Use the [adoption and upgrade workflow](README.md) to change a pin;
a newer installed copy of this skill is not permission to upgrade the project.

## Start here for a new app

When asked to build or plan a new agent app, adopt this framework for the first time, or
resume onboarding, follow the [startup wizard](references/startup-wizard.md) **before** the
implementation procedure. Read the guidelines, interview the owner and confirm the brief.
Then deliver the [design review pair](references/design-review.md) without waiting for a format
request: a self-contained multi-tab HTML proposal with embedded progress and task tracking,
plus a standalone, high-fidelity interactive HTML mockup identical to the one in the proposal.
Use the [proposal](templates/proposal.md) and [plan](templates/plan.md) as authoring inputs,
not substitute deliverables. No separate tracker page. Review scope before promoting the draft
plan; obtain separate authority to build. See the [examples index](docs/examples/README.md) and the Property AI and Clinic Referrals worked examples; adapt their form, not their domain.
During the interview, include a rough progress cue such as how many questions remain, and update
the estimate as new unknowns appear. Pause for review at each decision. A review, focused fix,
or already approved task does not restart discovery; respect the existing scope and pin.

## Non-negotiables

1. **Authority is a trusted binding.** Tenant, actor, workspace, session, run, role, and capability
   ceiling come from a signed request scope. Missing, stale, or mismatched binding fails closed.
   No "most recent workspace" fallback, no authority from tool arguments or prompts.
2. **A workspace is an authorization container.** Membership grants nothing outside it, and never
   grants another member's private memory, credentials, or integrations.
3. **Child runs never widen.** A delegated run repeats tenant, actor, and workspace, sets
   `parent_run_id`, and carries a tool ceiling that is a strict subset of the parent's remaining one.
4. **Bytes are the content truth; metadata is the visibility truth.** A change event is a refresh
   hint, never a state source. A visible file whose metadata says `pending` is a bug.
5. **Identity is stable, content is versioned.** `file_id` survives rename; `version_id` is
   immutable and never reused. Snapshot, restore, backup recovery, and conversation rewind are
   four different operations.
6. **One typed registry, declared effects.** Discovery and invocation apply the same tenant,
   workspace, role, mode, and ceiling filters. A hidden tool answers `TOOL_NOT_FOUND`, not
   `TOOL_NOT_ALLOWED`.
7. **Approval binds exact arguments.** An approval record names `tool_id`, `tool_version`,
   `run_id`, and `arguments_hash`; any argument change invalidates it. Agents cannot approve their
   own high-impact calls.
8. **Disconnect is not cancel.** Runs survive a closed view and reconnect with the same IDs.
   Live and replay feed one projection function; replay never re-executes a tool.
9. **Delegate narrowly.** One child first, only for a separable bounded task, with a reviewed
   worker manifest. A child failure is contained and reported, never silently converted to success.
10. **Memory, skills, recipes, and blueprints are separate and powerless.** They shape inputs and
    instructions; they never grant a role, a tool, a workspace, or a budget.
11. **The UI is a projection.** URL owns app tabs, workspace-relative path owns file tabs, drafts
    are data, and an agent-created file never steals the caret from someone typing. The shell
    adapts cleanly across phone (`< 600px` bottom drawer), tablet/foldable (`600–1023px` tabs +
    right rail), and desktop (`>= 1024px` dock) with `100dvh` viewport containment, container-local
    transcript scrolling, and scope controls embedded in the composer without starting a new session.
12. **Every failure is explicit.** One stable code per condition, shown to the caller and recorded
    redacted in audit. No silent empty result, no success animation over a failed write.

## Procedure

**1. Frame the trust boundary.** Name the tenant, the workspace kinds (personal or shared), the
actors (user, service, job), and the first-run mode. Produce a role/tool matrix and a failure list.
Start from [templates/role-tool-matrix.md](templates/role-tool-matrix.md) and
[references/workspaces-and-access.md](references/workspaces-and-access.md).

**2. Define the contracts you will test.** Pin stable identifiers, file states, run states, event
fields, artifact envelope, and failure codes before writing UI or tools. Copy the JSON examples in
[templates/](templates/README.md) and replace only the synthetic values. Keep field names and
codes identical across every document; a new code is a contract change.

**3. Build one vertical slice.** Attach a file, start one root run, delegate one bounded child,
render one typed table artifact, save Markdown and CSV, reconnect, replay, and deny a
cross-workspace read. The exact steps and expected identities are in
[references/acceptance.md](references/acceptance.md).

**4. Run acceptance and record evidence.** Execute the QA checklist, then the local checks:

```bash
python3 scripts/check_package.py
python3 scripts/test_package.py
```

The checker verifies frontmatter, every relative link, JSON parsing and schema conformance,
fixture hashes, cross-document identifiers/codes, the run-tree replay fields, and the denial
evidence. The second command runs deterministic offline fixture tests, including negative cases
for an undefined code, an equal child ceiling, replay drift, and a mutated child result. Record
what passed, what was fixture-only, and what remains untested. Do not call a fixture pass a live
end-to-end result. For Markdown a person will read, adopt the optional [`ai-prose-gate`](references/ai-prose-gate.md) capability and run `python3 scripts/ai_prose_gate.py <path>` before handing the file over; a non-zero exit blocks the handover.

## Package map

| File | Read it for |
|---|---|
| [references/workspaces-and-access.md](references/workspaces-and-access.md) | Ownership, binding, roles, grants, revocation, publication |
| [references/storage-and-artifacts.md](references/storage-and-artifacts.md) | Paths, versions, write protocol, artifacts, events, quotas, restore |
| [references/runtime-and-delegation.md](references/runtime-and-delegation.md) | Run contract, state machine, manifests, budgets, reconnect, replay |
| [references/mcp-and-policy.md](references/mcp-and-policy.md) | Tool registry, discovery, invocation, approval, credentials, audit |
| [references/workbench-ux.md](references/workbench-ux.md) | Regions, tabs, quick open, focus, drafts, states, themes |
| [references/retrofit-existing-app.md](references/retrofit-existing-app.md) | Retrofit checklist: menu completeness, folded rail, composer frame, stacking ladder, legacy CSS audit, media failure states |
| [references/explicit-context.md](references/explicit-context.md) | Optional `explicit-context`: framed composer, removable context chips, the pending-slot bus, signals vs episodes |
| [references/episode-timeline.md](references/episode-timeline.md) | Optional `episode-timeline`: ordered event projection, add-as-context and open actions, fixed status vocabulary |
| [references/ai-prose-gate.md](references/ai-prose-gate.md) | Optional `ai-prose-gate`: deterministic publishing gate for agent-written copy (banned constructions, em dash density, section skeletons) |
| [references/design-defaults.md](references/design-defaults.md) | Optional `design-defaults`: visual defaults for a new surface (radius, spacing, alignment, hierarchy, colour, identity) and the screenshot checklist before handover |
| [references/context-and-extensions.md](references/context-and-extensions.md) | Memory, runtime skills, recipes, blueprints, gated extras |
| [references/acceptance.md](references/acceptance.md) | Vertical slice, role/tool matrix, schemas, QA and portability checklists |
| [templates/README.md](templates/README.md) | Copyable matrix, manifests, schemas, fixtures, evidence sheet |
| [docs/examples/README.md](docs/examples/README.md) | Domain-diverse design-review examples and guidance on what not to copy |
| [templates/fixtures/customer-support/README.md](templates/fixtures/customer-support/README.md) | Synthetic backend contract fixture set (binding, files, artifact, run, denial) |
| [scripts/check_package.py](scripts/check_package.py) | Local link, schema, hash, replay, and cross-reference checker |
| [scripts/test_package.py](scripts/test_package.py) | Deterministic offline fixture tests, including the negative cases |

## Role and tool summary

Roles are workspace-relative. Tool reach is the intersection of role scope, run mode, binding
ceiling, worker manifest, and approval policy — never the union.

| Actor | Read | Write | External effect | Administer |
|---|---|---|---|---|
| `owner` | yes | yes | approval required | members, workspace, export |
| `editor` | yes | yes | approval required | own drafts only |
| `viewer` | yes | no | no | no |
| `svc_…` | per integration scope | per integration scope | explicit policy only | no |
| `job_…` | explicit grant | explicit grant | explicit grant | no |

The full matrix and worker-level tools are in [references/acceptance.md](references/acceptance.md)
§3–4; delegated and revocable grants are in
[references/workspaces-and-access.md](references/workspaces-and-access.md) §5.

## Failure behavior

Each reference ends with its own failure table and acceptance check. Use those codes verbatim.
Do not invent a second code for the same condition, and do not expose an internal reason code
where the contract requires a non-enumerating answer (for example `TOOL_NOT_FOUND` for a hidden
tool). If a condition is missing, add it to the owning reference first, then reuse it.

## Portability

Only prompts, domain tools, labels, locale catalogs, and provider wiring should change between
domains. A second domain keeps the binding, storage, run, policy, and acceptance contracts
unchanged; [references/acceptance.md](references/acceptance.md) §8.1 maps a non-support example.
Runtime adapters may differ in event transport and capability discovery; state which capabilities
you exercised and which you only assume.

## Scope

This package is documentation and fixtures. It does not ship a server, UI, database, MCP server,
or install step, and it contains no credentials, private data, or vendor identifiers. Optional
capabilities (share links beyond grants, jobs, alternate storage or providers, voice, public
links, multiplayer, extra renderers, offline shell) are gated in
[references/context-and-extensions.md](references/context-and-extensions.md) §8 and are not
required by the core contract.
