# Context and extensions

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: —
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it.

**Use when:** designing what the agent remembers, how it loads reusable know-how, how saved run
presets and workspace templates work, or deciding whether to ship an optional capability
(sharing beyond grants, jobs, alternate providers or storage, voice, public links, multiplayer).

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[storage and artifacts](storage-and-artifacts.md),
[runtime and delegation](runtime-and-delegation.md),
[MCP and tool policy](mcp-and-policy.md), [workbench UX](workbench-ux.md).

**Example used throughout:** the synthetic customer-support workbench. Tenant `t_acme`, shared
workspace `ws_cs_1042`, agent `usr_editor_bo`, coordinator worker `support.coordinator`. The
reader has personal preferences ("reply to German customers in German, formal register"), a
taught method ("always check the refund window before drafting"), a saved preset for ticket
summaries, and a workspace template for new cases. All text, IDs, and tickets are synthetic.

---

## 1. Four different things, four different owners

Most systems blur these into "prompts" or "config". Each blurs a different boundary and each has
a different failure mode, so keep them separate in storage, in review, and in the runtime.

| Kind | Answers | Scope | Written by | Loaded as | Failure if mixed |
|---|---|---|---|---|---|
| **Memory** | What should be remembered about this person or account | One `owner_actor_id` (optionally scoped to a subject) | The reader, or an approved proposal, or a bounded auto-learner | Text block in the prompt, capped and labelled | Private notes leak into shared work; a stale preference silently wins |
| **Runtime skill** | How work of this kind should be done | Tenant or workspace, versioned | Reviewed author | Instructions plus an allow-list, pinned by version | An unapproved instruction set gains tool reach |
| **Recipe** | A reusable set of run inputs and defaults | One owner by default; workspace-shareable only by explicit publish | The reader | Pre-filled composer fields | A preset quietly grants capability the reader did not choose |
| **Blueprint** | What a new workspace starts with | Tenant catalog; installed per workspace | Reviewed author, published deliberately | Files and settings created by an explicit install | A template writes unexpected files or carries code |

**The one-line rule:** memory says what is known, skills say how to work, recipes say what to run
with, blueprints say what to start from. None of them is authority. Authority still comes from the
binding ([workspaces and access](workspaces-and-access.md) §3).

### Stable names

| Field | Meaning |
|---|---|
| `memory_id` | `mem_<opaque>` |
| `owner_actor_id` | The one actor whose memory it is |
| `memory_kind` | `preference`, `constraint`, `fact`, `episode` |
| `memory_status` | `proposed`, `active`, `superseded`, `rejected`, `expired` |
| `scope` | `global` or a subject key such as a customer, a queue, or a project |
| `subject` | The entity the memory is about, when scoped |
| `source` | `manual`, `proposal`, `auto`, or `tap` (an explicit in-context confirmation) |
| `confidence` | Float in `[0,1]`; manual and approved rows are `1.0` |
| `superseded_by` | `memory_id` of the row that replaced this one |
| `topic_key` | Small open vocabulary used to detect contradiction |
| `expires_at` | Optional TTL for learned rows |
| `skill_id`, `skill_version` | Stable identity and pinned version of a runtime skill |
| `skill_status` | `proposed`, `approved`, `revoked`, `deprecated` |
| `recipe_id`, `recipe_version` | Saved preset identity |
| `blueprint_id`, `blueprint_revision` | Template identity |
| `install_id`, `install_status` | One blueprint installation: `pending`, `installed`, `failed`, `rolled_back` |

IDs are server-minted and never reused, including after rejection or deletion.

---

## 2. Scoped memory

Memory belongs to an actor, not to a workspace. It is the one store that must never be readable
by workspace membership ([workspaces and access](workspaces-and-access.md) §1, rule 4).

### What may be stored

| Kind | Example (synthetic) | Notes |
|---|---|---|
| `preference` | "Reply to German customers in German, formal register." | Shapes emphasis and style |
| `constraint` | "Never promise a refund before the 30-day window is checked." | Binds output; must be honored, and a conflict is surfaced, not averaged |
| `fact` | "Customer Support Case is handled by the escalations queue." | Dated; carries `as_of` if it can go stale |
| `episode` | "Last week we escalated a duplicate-charge case." | Background context; lowest rank |

Do **not** store as memory:

- a one-off number or status that will be wrong tomorrow;
- a judgment or recommendation ("this customer is lying", "approve the refund") — that is a
  view, and views stay proposal-only;
- a method ("how to triage a duplicate-charge ticket") — that is a skill;
- a secret, credential, or token, in any form;
- content copied out of a shared workspace file — the file is the source, the memory is a
  duplicate that will drift.

### Retrieval, not browsing

Two different jobs, two different tools. Conflating them is how a prompt gets flooded.

| Job | Surface | Contract |
|---|---|---|
| Shape this generation | Pack injection, e.g. `context_pack(owner, subject)` | Scoped match, ranked, capped (a small fixed maximum, e.g. 8), rendered as one labelled block |
| "What did I say about X?" | Search, e.g. `memory_search(owner, q)` | Keyword search over body and subject, bounded result count, another owner's rows never returned |
| "List everything of kind X" | List, e.g. `memory_list(owner, kind, source)` | Structured filters only |

Rules:

1. The agent must not widen the pack to browse the store. Widening a generation prompt is not a
   read tool.
2. The pack is bounded by a per-owner character or token budget. Exceeding it is resolved by
   pruning, never by truncating mid-sentence and calling the result complete.
3. A superseded row is never recalled. A row past `expires_at` is swept, not silently ignored.
4. Scope matching, ranking, and the cap live in one place. Two renderers for the same pack will
   drift; keep one, server-side, so the prompt and the UI cannot disagree.
5. Pack retrieval is **fail-open for optional guidance only**: an unavailable pack, a timeout, or
   an owner with nothing on record must not block the generation. It generates without the block
   and says nothing was applied. This exception is narrow: it covers the optional guidance pack
   and nothing else. Binding, identity, role, workspace, capability ceiling, approval, and every
   workspace read or write remain **fail-closed** per
   [workspaces and access](workspaces-and-access.md) §6 — if policy cannot be checked, the action
   is denied. Fail-open is correct here precisely because memory is guidance, not authority.

### Consent, auto-learning, and labelling

Auto-learning is optional. When enabled:

| Rule | Detail |
|---|---|
| One writer | Exactly one bounded job writes learned rows. Workers and the interactive agent propose; they do not write |
| Second-class rows | Learned rows start below manual confidence (e.g. `0.4`), are labelled `[auto]` wherever they are rendered, and are dropped below a floor |
| Deterministic consolidation | Dedupe on a normalized body, raise `confidence` on repeats, supersede on `(scope, subject, kind, topic_key)` equality with different text. No model decides add/update/delete |
| Contradiction is a key, not similarity | "Invoices in EUR" and "invoices in USD" share no words and contradict; two unrelated preferences share words and do not. Compare `topic_key`, do not embed |
| Budgeted | A per-owner budget covers manual plus learned rows. Overflow prunes learned rows first; a manual or approved row is never pruned to make room |
| Correctable | Every row is visible, filterable by `source`, editable, and deletable in the reader's own UI. Deleting cools the normalized body so the learner does not re-learn it |
| Never automatic for judgment | Views, ratings, and skills are never auto-written |

Manual and approved memory outranks learned memory. When a learned row conflicts with an
approved constraint, the approved constraint wins and the conflict is shown to the reader once.

### Where memory must not go

- Not into workspace files, exports, publications, or shared artifacts
  ([storage and artifacts](storage-and-artifacts.md) §11, check 10).
- Not into another actor's pack, including a workspace owner's or an administrator's.
- Not into audit records as free text; audits keep counts and identifiers, not bodies
  ([MCP and tool policy](mcp-and-policy.md) §7).
- Not into a child run's prompt beyond what the parent's pack already carried, and never as a
  capability grant.

---

## 3. Runtime skills

A runtime skill is instructions an agent loads and follows. Treat it as **untrusted executable
advice**: not code, but text that changes what the agent does with real tools.

### Descriptor

| Field | Meaning |
|---|---|
| `skill_id` | Stable identity, namespaced (`support.refund_window_check`) |
| `skill_version` | Integer; any change requires review |
| `skill_status` | `proposed`, `approved`, `revoked`, `deprecated` |
| `scope` | Tenant-wide, or allow-listed workspaces |
| `body` | Instructions, plain text or Markdown |
| `allowed_tool_ids` | Exact allow-list the skill may reference; never a wildcard |
| `input_schema`, `output_schema` | What the skill expects and returns, when it is structured |
| `provenance` | Author, origin, and the version this was derived from |
| `content_hash` | Hash of the canonical body |
| `review` | `reviewer_actor_id`, `reviewed_at`, `review_decision`, `review_note` |

### Rules

1. **Approval before loading.** Only `approved` skills load. A `proposed` skill may be shown to a
   reviewer; it is never injected into a live run.
2. **Pinned, not floating.** A run records `skill_id` + `skill_version`. A skill change creates a
   new version; in-flight runs keep the version they started with, consistent with the worker
   manifest rule in [runtime and delegation](runtime-and-delegation.md) §4.
3. **Skills cannot widen reach.** `allowed_tool_ids` is intersected with the worker manifest's
   allow-list and the binding's `capability_ceiling`. A skill that names a tool outside the run's
   ceiling fails at load with `SKILL_TOOL_DENIED`; the union is never taken.
4. **No secrets, no credentials, no endpoints with embedded tokens.** A skill may name a tool by
   `tool_id`; it never carries a key.
5. **Skills cannot self-modify.** An agent may propose a new skill or a new version; it may not
   approve, enable, or promote one. Self-authored instruction sets are reviewed by a human.
6. **Revocation is immediate for new runs.** Revoking a skill does not rewrite history; it stops
   new loads and marks the skill `revoked` in the UI.
7. **Provenance travels.** Copied or derived skills carry their origin. A skill of unknown origin
   is not eligible for approval.
8. **Budget the text.** Instructions count against the run's context budget. A skill that cannot
   fit is refused, not silently truncated.

Prompt text is not a skill, and a skill is not a prompt. A paragraph in a system prompt cannot
enable a tool; a skill cannot raise a budget or a role.

---

## 4. Recipes

A recipe is the reusable half of the composer: which pipeline to run plus the fields a reader
would otherwise retype.

### Field set

| Field | Meaning |
|---|---|
| `recipe_id`, `recipe_version` | Identity |
| `name`, `description` | Reader-facing labels |
| `pipeline` | The named run type, not a model id |
| `default_inputs` | Pre-filled fields: brief, mode, effort, output type |
| `target_selector` | What the run applies to (a case, a queue, the current canvas object) |
| `capability_hint` | What the reader thinks this needs, for display only |
| `owner_actor_id` | Who saved it |
| `visibility` | `private` (default) or `workspace` after an explicit share |

### Rules

1. A recipe fills inputs. It never bypasses approval, never sets a role, never adds a tool, and
   never raises a budget. Starting a run from a recipe goes through exactly the same binding,
   ceiling, approval, and budget checks as a hand-typed start.
2. `capability_hint` is advisory copy. If the resolved run needs more than the reader's ceiling,
   the start fails with `CEILING_EXCEEDED` and the UI explains which capability was missing. The
   recipe is not silently downgraded and not silently escalated.
3. Recipes are owner-scoped by default. Sharing one into a workspace is an explicit publish with
   a reviewable diff of `default_inputs`; it does not share the owner's memory or files.
4. A recipe that points at a skill or tool records the version at save time and reconciles at
   use time. If the referenced version is revoked, the recipe fails with
   `RECIPE_REFERENCE_REVOKED` rather than running the new version unannounced.
5. Recipes are not a place for prompts-as-policy: a `default_inputs` field is user input, and a
   value that claims an identity (`actor_id`, `workspace_id`) is rejected
   ([MCP and tool policy](mcp-and-policy.md) §3).
6. Editing a recipe is a new `recipe_version`. Runs already started keep their inputs.

---

## 5. Blueprints

A blueprint is workspace scaffolding: the starting files, the folder shape, and the settings a
new workspace of a given kind begins with ("New support case", "New course module").

### Rules

1. **Install is explicit and previewed.** The reader sees the list of paths, the file sizes, the
   settings that will change, and any skill or recipe the blueprint proposes to enable — then
   confirms. `install_status` goes `pending` → `installed`, or `failed`, and the whole install is
   one audited action with an `install_id`.
2. **Files, not code.** A blueprint creates file versions through the storage write path
   ([storage and artifacts](storage-and-artifacts.md) §4), with `origin = blueprint` and the
   acting `actor_id`. It never executes a script, never installs a package, never writes outside
   the workspace root, and never carries credentials.
3. **Precedence is stated.** On a non-empty workspace, the install must say what it does with an
   existing path: fail with `BLUEPRINT_CONFLICT`, create a suffixed copy, or (owner-only,
   explicit) replace a version. Silent overwrite is never acceptable.
4. **Published vs private.** A blueprint row is `published` or not. Publishing is a reviewable
   action by its author; an unpublished blueprint is owner-visible only.
5. **No implied capability.** A blueprint may include a skill or recipe reference; the install
   does not enable a `proposed` skill, and it does not grant a role. Each reference is resolved
   under the installer's own authority.
6. **Revision is additive and reversible.** Rolling back an install removes the files it created
   (as tombstones, not hard deletes) and restores settings it changed, and it never reverts files
   the reader edited after install. Record which paths were edited and leave them.
7. **Quota is checked before, not after.** An install that would exceed `quota_bytes` or
   `quota_files` fails before writing anything.

---

## 6. Separation invariants

The four kinds must not leak into each other's authority. These are the checks a reviewer should
run against any new feature in this area.

| Invariant | Violated when | Symptom |
|---|---|---|
| Memory never grants capability | A remembered phrase like "you can send replies" changes tool reach | A preference becomes a permission |
| Skill never widens reach | A skill's tool list is unioned with the manifest instead of intersected | An approved instruction set silently adds tools |
| Recipe never bypasses policy | A saved preset starts a run without approval or ceiling check | One click does something a typed start would refuse |
| Blueprint never executes | A template runs a script or enables an unapproved skill | Installing a template becomes remote code execution |
| Scope does not leak | A workspace owner's pack includes another member's memory | Membership reads private knowledge |
| Version does not float | A run picks up a changed skill or recipe mid-flight | Results are not reproducible |
| Judgment stays proposal-only | A model writes a rating, approval, or verdict as a memory | A conclusion becomes a "fact" |

Checklist for a design review:

- [ ] Each of the four has its own store, its own id, and its own review path.
- [ ] Every load path resolves a pinned version and records it on the run.
- [ ] Every capability path still ends at the binding, ceiling, and approval checks.
- [ ] Every write path records an accountable `actor_id` and an audit row.
- [ ] Private data has exactly one home, and export/publication excludes it.
- [ ] Failure of any of the four degrades the run honestly and does not invent data.

---

## 7. Review and trust policy

Default posture: **proposal first, human approves, everything versioned, everything reversible.**

| Object | Who may propose | Who may approve | What approval means |
|---|---|---|---|
| Memory | The reader; the interactive agent (proposal); an optional bounded learner (learned rows) | The reader, for their own memory | "This is true enough to shape my next run" |
| Skill | Any author in the tenant | A reviewer with workspace or tenant authority, never the author alone, never the agent that wrote it | "This instruction set may run with these tools" |
| Recipe | Its owner; the agent may draft one | The owner for private use; a workspace approver for a shared recipe | "These defaults may pre-fill a run" |
| Blueprint | Its author | The author to publish; the installer to install in a workspace | "These files and settings may be created here" |

Rules:

1. **A review is a decision with a record:** `review_decision` (`approve`, `reject`, `request
   changes`), `review_note`, `reviewer_actor_id`, `reviewed_at`, and the `content_hash` that was
   reviewed. A later body change invalidates the decision.
2. **Approval is bound to the exact content.** An approval for one `content_hash` does not carry
   to the next version.
3. **The agent cannot approve its own output.** It may propose, explain, and show a diff. It may
   not approve, enable, or self-install.
4. **Trust tiers are explicit.** A tenant may allow agent-authored proposals but require human
   review for anything that names a mutating tool, and may forbid external content from becoming
   a skill at all. State the tier; do not infer it.
5. **Untrusted sources stay untrusted.** Text imported from a web page, a ticket, or an uploaded
   document is data. It may be proposed as a memory or a skill candidate; it is never loaded as
   one without review. Prompt injection inside ingested content cannot promote itself.
6. **Rollback is a first-class action.** Reject, revoke, supersede, uninstall, and roll back are
   all explicit operations with audit rows. "Delete the row" is not a rollback story.
7. **Audit keeps decisions, not bodies.** Record identifiers, versions, hashes, decisions, and
   reason codes. Bodies and personal text stay out of the audit store.
8. **The UI shows provenance.** `[auto]`, "learned", "approved by", "from template", and the
   pinned version are visible where the reader consumes them, not only in an admin page
   ([workbench UX](workbench-ux.md) §10).

---

## 8. Optional capabilities, explicitly gated

These are **not** part of the first slice. Ship one only when a real second use case demands it,
and only after the gated core already holds. Each entry names what must be true first and what
must not be traded away.

| Capability | Status | Precondition | Must never |
|---|---|---|---|
| Sharing and publishing **beyond direct grants** | Optional | Direct grants, revocation, and role checks are working and tested | Become the only way to collaborate; readers of a link gain source access ([workspaces and access](workspaces-and-access.md) §5.4–5.5) |
| Scheduled runs and jobs | Optional | The same run contract, a narrow job principal, idempotency keys, budgets, and step receipts exist | Create a second write path or a broader authority than an interactive run |
| Alternate model providers | Optional | A provider-neutral capability class in the manifest, and no vendor model id anywhere in contracts or stored data | Change the run contract, the budget semantics, or the audit shape |
| Alternate storage backends | Optional | A storage interface with the same path, version, event, and reconcile rules | Change artifact identity or make bytes untraceable |
| Voice input/output | Optional | Text remains the canonical transcript; the same binding, approval, and audit path | Put audio in the workspace as an unmanaged file, or let voice bypass an approval |
| Public links | Optional | A frozen, redacted publication object with expiry and revocation | Expose a live workspace, a private memory, or an un-revoked mirror |
| Multiplayer / real-time co-editing | Optional | A conflict model (per-document versions), presence scoped to membership, and a clear owner | Turn a draft buffer into shared state, or let presence leak who is reading what |
| Themes beyond the default | Optional | The token/behavior split in [workbench UX](workbench-ux.md) §11 | Fork behavior, or fail the accessibility baseline |
| Additional artifact renderers | Optional | Unknown schema still degrades to text + download | Execute artifact payloads as code |
| Installable PWA / offline shell | Optional | Reads and drafts degrade honestly; queued writes are idempotent and conflict-checked | Present a cached body as live, or replay a queued side effect twice |

**How to say no in the design.** Write the optional feature into a "later" section with the
precondition, not into the contract. A contract that says "sharing is optional but every object
must be linkable" is a contract with a hidden requirement.

Financing or scope creep usually arrives as one of these. The test: does the feature add a
**new authority path**, or a new **view of existing authority**? New views are cheap (a reader, a
report, a filter). New authority paths need the full binding, ceiling, approval, and audit
treatment before they ship.

---

## 9. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| Pack request fails or times out | `CONTEXT_PACK_UNAVAILABLE` | Continue generation without the pack; note that nothing was applied (fail-open, guidance only) |
| Memory request for another owner | `MEMORY_SCOPE_MISMATCH` | Reject; audit; never confirm the row exists |
| Memory budget exceeded | `MEMORY_BUDGET_EXCEEDED` | Prune learned rows lowest-confidence first; never prune a manual row |
| Proposed skill loaded in a run | `SKILL_NOT_APPROVED` | Refuse the load; run continues without it, or fails if the manifest requires it |
| Skill names a tool outside the ceiling | `SKILL_TOOL_DENIED` | Refuse the load; audit; no union of tool sets |
| Skill version not pinned / not found | `SKILL_VERSION_UNPINNED` | Refuse; never substitute the latest version silently |
| Skill revoked between propose and load | `SKILL_REVOKED` | Refuse; show the reader the revocation |
| Skill body exceeds the context budget | `SKILL_CONTEXT_EXCEEDED` | Refuse; do not truncate mid-instruction |
| Recipe needs more than the reader's ceiling | `CEILING_EXCEEDED` | Refuse the start; name the missing capability |
| Recipe references a revoked skill or tool | `RECIPE_REFERENCE_REVOKED` | Refuse; offer to re-save against a current version |
| Blueprint install conflicts with an existing path | `BLUEPRINT_CONFLICT` | Stop before writing; report the conflicting paths |
| Blueprint carries code, a credential, or an escape path | `BLUEPRINT_UNSAFE` | Reject at publish and at install |
| Blueprint install exceeds quota | `QUOTA_EXCEEDED` | Reject before writing |
| Optional feature disabled for the tenant | `FEATURE_DISABLED` | Hide the surface; do not show a broken control |
| Provider unreachable | `PROVIDER_UNAVAILABLE` | Fail the run with usage recorded; never bill a retry loop silently |

Every failure names the object and leaves the reader with one next action. A missing memory, a
rejected skill, and a disabled feature must not look alike.

---

## 10. Acceptance check

**Setup**

- Tenant `t_acme`; workspace `ws_cs_1042` (editor `usr_editor_bo`, viewer `usr_viewer_cy`) and
  `ws_cs_1043` (owner `usr_owner_dee`).
- `usr_editor_bo` has three memories: a manual preference ("formal German replies"), a manual
  constraint ("check the refund window first"), and one learned `[auto]` row.
- Skills: `support.refund_window_check` v3 `approved` and v4 `proposed`; a skill v5 that names a
  tool outside the coordinator's allow-list.
- One private recipe "ticket summary", one shared recipe in `ws_cs_1042`.
- A blueprint "New support case" creating `notes/intake.md`, `exports/`, and proposing one skill.
- All content synthetic.

**Checks**

1. Generate as `usr_editor_bo`. Confirm the pack contains the two manual rows and the learned row
   labelled `[auto]`, and nothing from another owner.
2. Fetch the pack for `usr_viewer_cy`. Confirm none of `usr_editor_bo`'s rows appear, and a direct
   memory read for them returns `MEMORY_SCOPE_MISMATCH`.
3. Stop the pack service and generate again. Confirm the generation succeeds with
   `CONTEXT_PACK_UNAVAILABLE` recorded and no invented context.
4. Add learned rows until the owner budget is exceeded. Confirm learned rows are pruned first,
   both manual rows survive, and the next generation still renders.
5. Search for a stored preference by keyword. Confirm the row is returned from the search surface
   and that the generation pack was not widened to answer the query.
6. Run the coordinator with `support.refund_window_check`. Confirm the run records
   `skill_version = 3`, and that flipping the skill to v4 mid-run does not change the running
   run's behavior.
7. Attempt to load the `proposed` v4. Expect `SKILL_NOT_APPROVED` and no injection.
8. Approve v4 and confirm the approval is bound to that version's `content_hash`; change the body
   and confirm the prior approval no longer applies.
9. Attempt to load v5, which names a tool outside the coordinator's `allowed_tool_ids`. Expect
   `SKILL_TOOL_DENIED`, and confirm discovery still shows only the coordinator's own tools.
10. Have the agent propose a new skill. Confirm it lands as `proposed`, that the agent cannot
    approve it, and that it does not appear in any run's loaded set.
11. Start a run from the private recipe as `usr_viewer_cy`. Expect `CEILING_EXCEEDED` (or
    `ROLE_INSUFFICIENT`) with no run created — the preset must not have widened anything.
12. Start the same run from the shared recipe as `usr_editor_bo`. Confirm approval and budget
    checks run exactly as for a hand-typed start, and that the run records the recipe and version.
13. Revoke the skill the recipe references, then start it again. Expect
    `RECIPE_REFERENCE_REVOKED`; confirm no run started on the new version silently.
14. Install the blueprint into an empty workspace. Preview first, confirm the listed paths match
    what is created, and confirm each file carries `origin = blueprint` and the installer's
    `actor_id`.
15. Install the same blueprint into a workspace that already has `notes/intake.md`. Expect
    `BLUEPRINT_CONFLICT` with the conflicting path and no partial install.
16. Install a blueprint that carries an inline script or a token. Expect `BLUEPRINT_UNSAFE` at
    publish and at install; confirm nothing was written.
17. Roll back an install after editing one of its files. Confirm created files are tombstoned, the
    edited file is left intact and reported, and one audit row names the `install_id`.
18. Export `ws_cs_1042`. Confirm the export contains no memory rows, no private recipes, and no
    credentials.
19. Disable the optional "public links" feature for the tenant. Confirm the surface is hidden and
    a direct API call returns `FEATURE_DISABLED`, not a broken page.
20. Inspect audit rows for checks 2, 6–13, and 15–17. Expect `actor_id`, the object id and
    version, `policy_decision`, and a reason code — no memory bodies, skill bodies, or recipe text.

**Pass criteria**

- Memory is owner-scoped, labelled, bounded, and never appears in shared artifacts or exports.
- Skills load only when approved and pinned, and can never widen the run's tools.
- Recipes and blueprints change inputs and starting files only; every run and every write still
  passes binding, ceiling, and approval.
- No optional capability is required by the core contract, and a disabled one fails as
  `FEATURE_DISABLED`.
- Every rejection is explicit, audited, and reversible.
