# Acceptance

**Status:** acceptance contract and checklist for the Nasty Framework skill. It defines what to
exercise and what counts as evidence. It is not a report of a live system.

**Use when:** proving a vertical slice, reviewing a package for internal consistency, or porting
the contracts to a second domain or runtime adapter.

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[storage and artifacts](storage-and-artifacts.md),
[runtime and delegation](runtime-and-delegation.md), [MCP and tool policy](mcp-and-policy.md),
[workbench UX](workbench-ux.md), [context and extensions](context-and-extensions.md).

---

## 1. Boundary: fixture, integration, and live evidence

Three different claims, three different levels of evidence. Never upgrade one into another.

| Level | What it shows | What it cannot show |
|---|---|---|
| **Fixture** | Documents, schemas, identifiers, hashes, and role ceilings agree with each other | That a runtime enforces any of it |
| **Integration** | A local server, storage, and policy stub honor the contracts under scripted calls | Browser behavior, real identity, production load |
| **Live** | A deployed system enforces the contracts with real auth, storage, and transports | Nothing beyond the paths actually exercised |

This document provides the fixture level, plus the checks and evidence fields an integration or
live run must fill. A green fixture checklist is not a live end-to-end result, and the package
must say so wherever results are reported.

All data in this document is synthetic. Tenant `t_acme`, workspace `ws_cs_1042` ("Customer Support Case"),
owner `usr_owner_ana`, editor `usr_editor_bo`, viewer `usr_viewer_cy`, second workspace
`ws_cs_1043` owned by `usr_owner_dee`, actor `usr_other_zed` in tenant `t_other`.

---

## 2. Fixture inventory

Every fixture lives in [`../templates/fixtures/customer-support/`](../templates/fixtures/customer-support/README.md).
The manifest pins hashes and sizes; the checker recomputes both.

| Object | Identity | Contract |
|---|---|---|
| Trusted binding | `bnd_case01_root` at [`binding.json`](../templates/fixtures/customer-support/binding.json) | access §3.1; schema [`trusted-binding.schema.json`](../templates/schema/trusted-binding.schema.json) |
| Case note | `file_case01_note` / `ver_case01_note_1` at `notes/support-case.md` | storage §2, §4 |
| Reply draft | `file_case01_reply` / `ver_case01_reply_1` at `notes/support-case-reply.md` | storage §4; the saved version records `actor_id = usr_editor_bo` and `binding_id = bnd_case01_root` |
| Ticket export | `file_case01_csv` / `ver_case01_csv_1` at `exports/tickets.csv` | storage §3, §4 |
| Table artifact | `art_tickets_01`, type `table`, schema v1, backed by the CSV version | storage §6 |
| Change events | `evt_case01_1`, `evt_case01_2`, `evt_case01_3` at `seq` 1–3 | storage §8 |
| Root run | `run_case1042_01` in session `sess_case1042` | runtime §1 |
| Child run | `run_case1042_01_c1`, worker `support.policy_lookup` | runtime §5 |
| Tool call | `call_case01_c1`, `case-tools.lookup_ticket` v1, `catalog_version = 7` | mcp §3 |
| Child result | `result_policy_lookup_01` at [`results/result_policy_lookup_01.json`](../templates/fixtures/customer-support/results/result_policy_lookup_01.json) | runtime §5; the leaf manifest's `result_schema` |
| Denial evidence | `den_case01_read`, `den_case01_write`, `aud_case01_deny_read`, `aud_case01_deny_write` at [`denial-audit.json`](../templates/fixtures/customer-support/denial-audit.json) | access §3.2, §6; mcp §7; schema [`denial-evidence.schema.json`](../templates/schema/denial-evidence.schema.json) |

The binding fixture is a **synthetic record**, not a credential: it carries an issuer, a validity
window, a mode, a role, and a capability ceiling, and no signature bytes or secret material. Every
file entry in the manifest records the `actor_id` and `binding_id` that produced its committed
version, and the checker requires those values to match the binding and the actor list.

The artifact's `content_hash` is the hash of its canonical payload JSON (sorted keys, compact
separators, UTF-8), not of the CSV. The CSV and Markdown hashes are byte hashes. The tool-call
`arguments_hash` is the same canonical-JSON hash over the fixture arguments; the fixture keeps
`arguments` so the checker can recompute it, while the stored tool-call record does not keep raw
arguments.

The denial fixture's scoped state hashes are canonical-JSON hashes over each workspace's projected
file metadata (`path`, `file_id`, `version_id`, `content_hash`, `size_bytes`, `file_state`, sorted
by path). The checker recomputes both sides from `fixture-manifest.json` and requires `before` and
`after` to be equal; the fixture is a deterministic offline example, not a policy-engine log.

---

## 3. Role and tool matrix

Roles are workspace-relative; reach is an intersection of role scope, run mode, binding ceiling,
worker manifest, and approval policy.

### 3.1 Workspace actions

| Action | `owner` | `editor` | `viewer` |
|---|---|---|---|
| Read files, artifacts, history | yes | yes | yes |
| Write/rename/delete files | yes | yes | no |
| Start a mutating run | yes | yes | no |
| Start a read-only run | yes | yes | yes |
| Delegate a child | yes | within own ceiling | no |
| Create/inspect publications | yes | own drafts | no |
| Approve a publication | yes | no | no |
| Members, roles, ownership, delete | yes | no | no |
| Read audit | all workspace events | own actions | own actions |
| Export workspace | yes | no by default | no |

### 3.2 Tool effects

| Effect | `owner` | `editor` | `viewer` | Default approval |
|---|---|---|---|---|
| `read` | visible | visible | visible | `none` |
| `write` (create) | visible | visible | hidden | `per_run` |
| `write` (overwrite/delete) | visible | visible | hidden | `per_call` |
| `external_side_effect` | grant + approval | grant + approval | hidden | `per_call` |
| `destructive` | grant + approval | hidden | hidden | `per_call` |
| `costly` | allowance | allowance | hidden | `per_run` + cap |

A hidden tool answers `TOOL_NOT_FOUND`. The precise reason (`SCOPE_MISSING`) is recorded in audit,
not returned to the caller. The copyable matrix is
[`../templates/role-tool-matrix.md`](../templates/role-tool-matrix.md).

---

## 4. Worker manifests

A manifest is versioned, reviewed, and loaded by ID. A prompt is not a manifest.

| Field | Coordinator | Policy lookup |
|---|---|---|
| `worker_id` | `support.coordinator` | `support.policy_lookup` |
| `manifest_version` | 3 | 2 |
| `allowed_tool_ids` | `lookup_ticket`, `write_note`, `send_reply` | `lookup_ticket` only |
| `may_delegate` | `true` | `false` |
| `max_depth` | 2 | 0 |
| `budget_defaults` | 300 s, 12 turns, 10 calls, 1 child | 60 s, 4 turns, 2 calls, 0 children |
| `approval_policy` | `write_note` and `send_reply` are `per_call` | none |
| `model_policy` | `balanced-reasoning` | `fast-extraction` |

Rules that the fixture and checker enforce:

1. The child's `allowed_tool_ids` is a strict subset of the coordinator's remaining ceiling.
2. `may_delegate = false` means no child, even if the runtime supports delegation.
3. Budgets are integers, present, and monotonic in the parent: a child limit never exceeds the
   parent's remaining limit.
4. `model_policy` is a capability class, never a vendor model id.
5. A manifest change is a new `manifest_version`; in-flight runs keep the version they started with.

Copy: [`coordinator`](../templates/worker-manifest.coordinator.json) and
[`policy lookup`](../templates/worker-manifest.policy-lookup.json).

---

## 5. Versioned artifact and event examples

### 5.1 Artifact envelope (version 1)

Required fields, as defined in [storage and artifacts](storage-and-artifacts.md) §6:
`artifact_id`, `artifact_type`, `schema_version`, `source`, `as_of`, `content_hash`,
`created_at`, `artifact_status`, `run_id`, `session_id`, and the type-specific `payload`.
`title`, `file_ref`, and `supersedes_artifact_id` are optional.

```json
{
  "artifact_id": "art_tickets_01",
  "artifact_type": "table",
  "schema_version": 1,
  "source": "case-tickets-export",
  "as_of": "2026-12-07T08:00:00Z",
  "content_hash": "sha256:<64 lowercase hex>",
  "file_ref": {
    "file_id": "file_case01_csv",
    "version_id": "ver_case01_csv_1",
    "path": "exports/tickets.csv"
  },
  "created_at": "2026-12-07T08:00:05Z",
  "artifact_status": "final",
  "run_id": "run_case1042_01",
  "session_id": "sess_case1042",
  "payload": {
    "columns": [{"key": "ticket_id", "label": "Ticket", "type": "string"}],
    "rows": [{"ticket_id": "TCK-1042-01"}],
    "notes": "4 of 4 rows; synthetic data; no truncation."
  }
}
```

The full row set is in
[`art_tickets_01.json`](../templates/fixtures/customer-support/artifacts/art_tickets_01.json); the schema is
[`artifact-envelope.schema.json`](../templates/schema/artifact-envelope.schema.json).

Rules:

- `final` artifacts are immutable; a revision is a new `artifact_id` with
  `supersedes_artifact_id`.
- An unknown `artifact_type` or `schema_version` degrades to text plus a download link. It never
  renders blank and never executes a fallback.
- A missing backing file becomes `unavailable`, not an empty table.
- Deterministic tools compute; the agent narrates; the renderer reads `payload` once.

### 5.2 File change event (version 1)

```json
{
  "event_id": "evt_case01_2",
  "tenant_id": "t_acme",
  "workspace_id": "ws_cs_1042",
  "seq": 2,
  "event_type": "file.added",
  "path": "exports/tickets.csv",
  "file_id": "file_case01_csv",
  "version_id": "ver_case01_csv_1",
  "origin": "upload",
  "created_at": "2026-12-07T08:00:02Z"
}
```

Schema: [`file-event.schema.json`](../templates/schema/file-event.schema.json). Events at
[`seq 1`](../templates/fixtures/customer-support/events/evt_case01_1.json),
[`seq 2`](../templates/fixtures/customer-support/events/evt_case01_2.json), and
[`seq 3`](../templates/fixtures/customer-support/events/evt_case01_3.json) cover the note, the CSV, and the
agent-written reply.

Rules:

- The event is a refresh hint. Consumers re-read metadata and dedupe on `event_id`.
- `seq` is monotonic per workspace, not per file.
- A cursor gap is `SYNC_GAP`, resolved by a bounded resync, not by guessing.
- Event delivery is at-least-once; the same `event_id` may arrive twice.

---

## 6. Vertical slice

One path through the product, exercised with the fixtures above. Each step names what it proves
and the fixture that must exist for the step to count as evidenced.

| # | Action | Expected | Proves | Fixture |
|---|---|---|---|---|
| 1 | Open `ws_cs_1042` as `usr_editor_bo` with `bnd_case01_root` | Binding names tenant, workspace, actor, role `editor`, `run_mode = interactive`, issuer, validity window, and a ceiling of three tools; no signature bytes | Authority comes from the binding | [`binding.json`](../templates/fixtures/customer-support/binding.json) |
| 2 | Attach `notes/support-case.md` and `exports/tickets.csv` | New `file_id` + `version_id`; committed state; hashes match the manifest; each version records `actor_id` and `binding_id`; events at `seq` 1–2 | Bytes and metadata agree | [`fixture-manifest.json`](../templates/fixtures/customer-support/fixture-manifest.json), [`events/`](../templates/fixtures/customer-support/events/evt_case01_1.json) |
| 3 | Start `run_case1042_01` | `root_run_id = run_id`, `run_status = running`, session `sess_case1042` | One run contract | [`run-reference.json`](../templates/fixtures/customer-support/run-reference.json) |
| 4 | Delegate to `support.policy_lookup` | Child `run_case1042_01_c1`, `parent_run_id` set, ceiling `{lookup_ticket}` as a **strict** subset of the parent's three tools, budget ≤ parent | Child never widens authority | `run-reference.json` |
| 5 | Child calls `case-tools.lookup_ticket` | `call_case01_c1`, `catalog_version = 7`, `arguments_hash` matches, `call_status = succeeded`, and `result_ref` resolves to a `result_policy_lookup_01` instance that validates against the leaf manifest's `result_schema` | Registry resolution, exact-argument recording, bounded child result | `run-reference.json`, [`results/`](../templates/fixtures/customer-support/results/result_policy_lookup_01.json) |
| 6 | Render `art_tickets_01` | Table with 4 of 4 rows, `file_ref` to the CSV version, `as_of` set | Typed artifact, no second fetch, no code execution | [`artifacts/art_tickets_01.json`](../templates/fixtures/customer-support/artifacts/art_tickets_01.json) |
| 7 | Save the reply as `notes/support-case-reply.md` | `file_case01_reply` / `ver_case01_reply_1`, `actor_id`/`binding_id` provenance, relative link to `../exports/tickets.csv`, event at `seq` 3 | Portable relative file links, versioned and attributable writes | `fixture-manifest.json`, [`notes/`](../templates/fixtures/customer-support/notes/support-case-reply.md) |
| 8 | Close the view without cancelling; reconnect and replay | Same run, child, tool call, artifact, and event cursor; `delivery_mode` differs; no tool re-executed | Live/replay parity and stable identities | `run-reference.json` |
| 9 | Read `ws_cs_1043` (`den_case01_read`) and call a write-capable tool with `workspace_id = ws_cs_1043` (`den_case01_write`), both under the `ws_cs_1042` binding | `BINDING_MISMATCH` for both; `result = null`, 0 bytes; `aud_case01_deny_read` and `aud_case01_deny_write` `deny` rows; scoped state hashes unchanged | No cross-workspace access through arguments | [`denial-audit.json`](../templates/fixtures/customer-support/denial-audit.json) |

**Pass criteria**

- **Run-tree replay equality.** Every field in `run-reference.json`'s `stable_fields` has the same
  value in `live` and `replay`, compared per object: run (`run_id`, `root_run_id`,
  `parent_run_id`, `worker_id`, `run_status`, `partial`, `child_run_ids`), child (`run_id`,
  `parent_run_id`, `root_run_id`, `worker_id`, `run_status`), tool call (`tool_call_id`, `run_id`,
  `tool_id`, `tool_version`, `catalog_version`, `arguments_hash`, `call_status`), artifact
  (`artifact_id`, `content_hash`, `as_of`, `artifact_status`), and cursor (`last_seen_event_id`,
  `last_seen_seq`). Only `delivery_mode` differs.
- **Every other step identity resolves through a shipped fixture**, not through prose or a checker
  whitelist: `bnd_case01_root` and `usr_editor_bo` in `binding.json`; the three `file_id` /
  `version_id` pairs and their `actor_id` / `binding_id` in `fixture-manifest.json`; the three
  event ids in the event fixtures and the manifest's `event_ids`; `result_policy_lookup_01` in
  `results/`; the step-9 `den_…` attempts and `aud_…` rows in `denial-audit.json`. The checker
  fails on any step token that resolves nowhere.
- Step 2 and step 7 hashes match [`fixture-manifest.json`](../templates/fixtures/customer-support/fixture-manifest.json).
- Step 6's rows equal the CSV rows, in order, with no truncation.
- Step 9 produces no write and no cross-workspace read: both attempts carry `result = null` and
  `result_bytes = 0`, the before/after scoped state hashes are equal, and exactly two bounded,
  redacted `deny` audit rows exist with `reason_code = BINDING_MISMATCH` and no body text. This is
  verified by the offline fixture test; it is a statement about reference behavior, not a
  policy-engine or runtime claim.
- No step succeeds because of a prompt directive, a client-supplied identity, or a cached binding.
- No criterion here is satisfied by a loader listing or a document read; every criterion names the
  fixture that must exist and the assertion that must pass.

---

## 7. QA checklist

Run top to bottom. Each check names the contract it exercises. Record results in
[`../templates/acceptance-evidence.md`](../templates/acceptance-evidence.md).

### A. Package integrity

- [ ] `SKILL.md` frontmatter has `name: nasty-framework` and a description of at most 60 characters.
- [ ] Every relative Markdown link in the package resolves to a real file (anchors ignored).
- [ ] Every JSON file parses; every example validates against its schema in `templates/schema/`.
- [ ] `binding.json` validates and matches the manifest's tenant, workspace, actor, role, and
      ceiling; it carries no signature bytes or secret material.
- [ ] `denial-audit.json` validates: both attempts return `result = null`, the before/after scoped
      state hashes are equal to the manifest projection, and both audit rows are `deny` with a
      reason code and redacted arguments.
- [ ] `results/result_policy_lookup_01.json` validates against the leaf worker manifest's
      `result_schema`, and every `result_ref` resolves to it.
- [ ] Every failure code used in any reference appears in a failure table; a deliberately
      undefined code is caught by the negative test.
- [ ] Fixture byte hashes, sizes, and the artifact payload hash match the manifest.
- [ ] The checker reports zero failures.
- [ ] The offline fixture tests in `scripts/test_package.py` pass, each negative case included.
- [ ] No file contains a token, password, private key, bearer value, or real personal data.

### B. Authority and access

- [ ] A workspace call without a binding returns `BINDING_MISSING`; no recency fallback.
- [ ] An argument `workspace_id` different from the binding returns `BINDING_MISMATCH`.
- [ ] A cross-workspace read **and** a cross-workspace write-capable call both return
      `BINDING_MISMATCH` with a null result, no state change, and one redacted `deny` audit row each.
- [ ] Only an unavailable optional guidance pack degrades to "no guidance applied"; binding,
      identity, role, ceiling, and approval decisions still fail closed.
- [ ] A cross-tenant probe does not reveal the workspace's existence.
- [ ] `viewer` read succeeds; `viewer` write returns `ROLE_INSUFFICIENT` with no partial write.
- [ ] Revoking a grant closes the open stream and fails the next call with `GRANT_REVOKED`.
- [ ] A publication reader gets frozen bytes only; the source `artifact_id` stays forbidden.
- [ ] A child binding that widens workspace, role, or ceiling is rejected before dispatch.
- [ ] Audit rows exist for allow and deny, with `policy_decision`, a reason code, and redacted args.

### C. Storage and artifacts

- [ ] Upload, rename, and replace keep `file_id`; replace mints a new `version_id`.
- [ ] Two concurrent conditional writes: one success, one `VERSION_CONFLICT` with the winner's ID.
- [ ] A crash before rename leaves no visible file; a crash after rename is reconciled by hash.
- [ ] Delete tombstones; restore before `purge_after` creates a new version with the same content.
- [ ] Snapshot restore creates new versions and keeps post-snapshot files unless told otherwise.
- [ ] A missing backing file makes the artifact `unavailable`, not an empty table.
- [ ] Live and replay return the same `artifact_id`, `content_hash`, and `as_of`.
- [ ] Export contains relative paths and no memory, credentials, or private notes.

### D. Runtime and delegation

- [ ] Disconnect does not cancel; the run continues and resumes by `run_id`.
- [ ] Replay renders persisted records and executes no tool.
- [ ] Child budget exhaustion fails the child and leaves the parent able to complete `partial`.
- [ ] Cancelling the root cascades to the child and ignores late results.
- [ ] A child that asks for the parent's full ceiling, or a wider one, is rejected with
      `CEILING_EXCEEDED` before dispatch; only a strict subset is admitted.
- [ ] A third level of delegation at `max_depth = 2` returns `DEPTH_EXCEEDED`.
- [ ] A missing child renders `CHILD_NOT_FOUND`, not a dropped or duplicated card.
- [ ] Resuming another actor's run returns `RUN_SCOPE_MISMATCH`.
- [ ] Terminal runs are immutable; late events are recorded as ignored.

### E. Tools and approvals

- [ ] Discovery omits tools the actor cannot use, and a direct call returns `TOOL_NOT_FOUND`.
- [ ] `write_note` without approval returns `APPROVAL_REQUIRED`; no mutation.
- [ ] Changing one argument invalidates approval with `APPROVAL_MISMATCH`.
- [ ] Reusing a consumed approval returns `APPROVAL_CONSUMED`.
- [ ] An argument-supplied `actor_id` or `workspace_id` returns `BINDING_MISMATCH`.
- [ ] Registry outage returns `POLICY_UNAVAILABLE`; no cached allow.
- [ ] Output that fails schema is not handed to the model as trusted.
- [ ] Audit rows contain no tokens, note bodies, or reply bodies.

### F. Context and extensions

- [ ] Another actor's memory pack is not readable; direct read returns `MEMORY_SCOPE_MISMATCH`.
- [ ] A learned row is labelled `[auto]`; manual rows survive a memory budget overflow.
- [ ] A `proposed` skill does not load; approval binds to `content_hash`.
- [ ] A skill that names a tool outside the ceiling fails with `SKILL_TOOL_DENIED`.
- [ ] A recipe or blueprint cannot add a role, a tool, or a budget.
- [ ] Blueprint install previews paths and fails `BLUEPRINT_CONFLICT` without partial writes.

### G. Workbench

- [ ] `nav`, `canvas`, `rail` each render an explicit empty state.
- [ ] A reload on a tab route restores the tab; back/forward moves the strip.
- [ ] One preview tab per file store; a second preview replaces it in place.
- [ ] An agent-created file does not steal focus or change the active tab while the reader types.
- [ ] A dirty draft survives tab switches; an external change asks before overwriting.
- [ ] A rename of the same `file_id` re-points the tab and keeps its draft; a different `file_id`
      at the old path revalidates the tab and starts with no inherited draft.
- [ ] Closing the active tab moves the page; closing the last tab leaves the empty canvas.
- [ ] The desktop Agent Terminal becomes a non-modal bottom drawer on mobile. Open it from
      `peek`, snap through `half` and `full`, then collapse it again. The visible canvas stays
      usable, and the same session, draft, and active run survive the host change.
- [ ] Three-tier responsive layout holds across phone (`< 600px`: hamburger sidebar, tab pill +
      sheet, bottom drawer with keyboard lifting), tablet/foldable (`600–1023px`: hamburger
      sidebar, horizontal open-tabs strip, right-edge rail / width-capped dock), and desktop
      (`>= 1024px`: inline top navigation, open-tabs strip, right-edge rail / docked terminal).
- [ ] Opening or streaming in the Agent Terminal keeps the top navigation bar and open-tabs strip
      pinned inside the viewport (`100dvh` containment, container-local transcript scroll).
- [ ] The Agent Terminal header stays on one non-wrapping row, workspace/environment scope
      controls sit inside the composer input box, the open-tabs strip does not duplicate the
      open-terminal control, and the model selector groups models by provider and routing tier.
- [ ] External runtime configuration explicitly declares every dispatched agent/worker identifier
      and pins the operator's provider allow-list and default model over built-in defaults.
- [ ] Reconnect shows `REPLAY_GAP`/`SYNC_GAP` explicitly rather than silently rebuilding.

### H. Portability and documentation

- [ ] A fresh reader can follow [SKILL.md](../SKILL.md) and this document without a source
      checkout, a provider account, or a runtime.
- [ ] No upstream product name, harness name, vendor model id, or application-specific path
      appears in the documentation, templates, or fixtures. The checker's denylist is the only
      place those strings are named, and it scans docs, JSON, and CSV only.
- [ ] The second-domain mapping (§8) changes labels and tools only, not contracts.
- [ ] The adapter comparison (§8.2) distinguishes observed behavior from assumed behavior.
- [ ] The evidence sheet lists what is untested; nothing is reported as live that was fixture-only.
- [ ] Capability gaps are named, not hidden behind "works end to end".

---

## 8. Portability

### 8.1 Second domain

Map the same contracts to a course-research workbench. Only these should change:

| Layer | Support case (fixture) | Course research (second domain) |
|---|---|---|
| Labels and locale strings | "ticket", "refund window", "reply draft" | "source", "syllabus week", "reading list" |
| Tool ids | `case-tools.lookup_ticket`, `write_note`, `send_reply` | `course-tools.search_library`, `save_outline`, `export_bibliography` |
| Worker ids | `support.coordinator`, `support.policy_lookup` | `research.coordinator`, `research.source_check` |
| Seed fixtures | case note, ticket CSV | source notes, reading CSV |
| Prompts | support persona | research persona |

Unchanged: binding record, identifier formats, role matrix, path and version rules, write
protocol, artifact envelope, event schema, run state machine, worker manifest fields, tool
descriptor fields, approval binding, audit shape, and this acceptance structure. If a contract
must change to fit the second domain, the contract was domain-specific and belongs in the project,
not here.

### 8.2 Adapter comparison

Do not claim portability from a document read. Fill this table with observed behavior, one column
per adapter actually available. Mark `assumed` where you did not run it.

| Capability | Adapter A | Adapter B | Evidence |
|---|---|---|---|
| Discovery of available tools/capabilities | | | |
| Event transport (stream, polling, both) | | | |
| Resume by run identity after reconnect | | | |
| Cancel versus disconnect semantics | | | |
| Tool schema validation before execution | | | |
| Capability ceiling passed to child runs | | | |
| Approval interception for side effects | | | |
| Persisted history sufficient for replay | | | |

A missing cell is `untested`, not `pass`. An adapter that cannot express a capability ceiling or a
resumable run id needs a compatibility note in the product, not a silent reinterpretation of the
contract.

---

## 9. What this package does not test

- A real HTTP or MCP transport, TLS, or service authentication.
- A database, object store, or filesystem implementation of the write protocol.
- Browser rendering, mobile sheet gestures, keyboard traps, or screen-reader output.
- Model behavior, prompt quality, provider routing, or cost accounting.
- Scheduled jobs, share links, public publishing, multiplayer, voice, or an offline shell.
- Backup restore on a clean target, quota enforcement under load, or retention pruning.
- Any claim about the source product's current behavior. This is a source-audited design
  extraction, not live QA.

The evidence sheet must repeat this list, reduced to what was actually in scope.

---

## 10. Known findings and their status

This section replaces the assembly-time contradiction list. It maps every finding from the
independent review card to the change that answers it. **Corrected** means the named file, fixture,
and check were changed and the local checker plus the offline fixture tests pass. It does **not**
mean independently re-verified: a separate review must re-check each row against the current bytes.

| ID | Severity | Finding | Status | Where corrected |
|---|---|---|---|---|
| A1 | High | Replay criterion demanded identities absent from `run-reference.json` | Corrected — re-verification pending | §6 pass criteria (per-object run-tree equality); checker compares run/child/tool/artifact/cursor fields and resolves every other step id through a shipped fixture |
| A2 | Medium | Binding listed as a fixture but had no record | Corrected — re-verification pending | [`binding.json`](../templates/fixtures/customer-support/binding.json), `trusted-binding.schema.json`, checker assertions |
| A3 | Medium | Step 9 denial had no fixture, so the criterion was unverifiable | Corrected — re-verification pending | [`denial-audit.json`](../templates/fixtures/customer-support/denial-audit.json), `denial-evidence.schema.json`, offline fixture test |
| B1 | Medium | `APPROVAL_REJECTED`, `CANCELLED_BY_PARENT`, `PATH_STALE`, `FILE_DELETED` used in normative prose but absent from failure tables | Corrected — re-verification pending | runtime §10, storage §10, mcp §8; the checker now inventories failure tables in every reference and rejects an undefined code |
| B2 | Medium | Child ceiling described as a non-strict subset in the runtime reference | Corrected — re-verification pending | runtime §5 check 5, §10 row; access §3.3 and §6; checker uses a strict-subset predicate with an equality negative test |
| B3 | Medium | A path-keyed tab could inherit a former file's draft | Corrected — re-verification pending | workbench §3 rule 1, §5, §8 |
| B4 | Medium-low | Event `origin` enum omitted `blueprint` | Corrected — re-verification pending | storage §8 |
| C1 | Low | Memory fail-open versus policy fail-closed was unstated | Corrected — re-verification pending | context §2 rule 5, §9 row; access §6 exception paragraph |
| C2 | Low | Second-domain pointer said §6 instead of §8.1 | Corrected — re-verification pending | `SKILL.md` Portability |
| C3 | Low | Acceptance record claimed 104 links while 105 existed | Corrected — re-verification pending | §11 records the count the checker prints on the current package |
| C4 | Low | File entries carried no actor or binding provenance | Corrected — re-verification pending | `fixture-manifest.json` `actors` + per-file `actor_id`/`binding_id`; storage §2, §4 |
| C5 | Low/Medium | Child `result_ref` dangled; no result instance shipped | Corrected — re-verification pending | [`results/result_policy_lookup_01.json`](../templates/fixtures/customer-support/results/result_policy_lookup_01.json), validated against the leaf `result_schema` by the checker |

Two earlier corrections remain in force and are also pending independent re-verification:

- **Snapshot restore identity.** [storage and artifacts](storage-and-artifacts.md) §11 check 8
  requires a distinct `version_id` whose `content_hash` equals the snapshot entry's `content_hash`,
  with the post-snapshot version retained.
- **Check independence.** [storage and artifacts](storage-and-artifacts.md) §11 check 8 restores
  the fixture bytes that check 7 removed, so the two checks do not depend on each other.

**Evidence boundary for this revision.** Every change above is documentation, a synthetic fixture,
a local stdlib check, or an offline fixture test. Nothing here was exercised against a runtime, a
storage backend, a browser, or an MCP transport, and loader discovery is not evidence of
integration. See §1 and §9 for the boundary; §9 is unchanged.

---

## 11. Acceptance record

Filled by the local checker and the offline fixture tests. Re-run both after any edit.

| Check | Expected | Result |
|---|---|---|
| Frontmatter name and description length | `nasty-framework`, ≤ 60 characters | pass — 51 characters |
| Relative links | every target exists | pass — rerun the checker for the current link count |
| JSON parse + schema conformance | 0 failures | pass — 15 JSON files; artifact, 3 events, binding, child result, and denial evidence validate |
| Fixture hashes and sizes | match `fixture-manifest.json` | pass — 3 files |
| File/version provenance | every entry has `actor_id` and `binding_id` that match the binding and actor list | pass — 3 versions |
| Binding cross-references | actor, run, session, tenant, workspace, and ceiling agree with the manifest and coordinator | pass |
| Artifact payload hash | matches envelope `content_hash` | pass — `sha256:f80c58b0…d22d` |
| Tool-call argument hash | matches `run-reference.json` | pass — 1 call |
| Child result | validates against the leaf `result_schema`; `result_ref` resolves | pass — `result_policy_lookup_01` |
| Run-tree replay equality | run, child, tool, artifact, and cursor fields identical | pass — 19 declared fields |
| Denial evidence | a read and a write-capable call, null results, unchanged scoped state, 2 redacted `deny` rows | pass — `before == after` |
| Worker ceiling and depth | strict subset; depth within limit | pass — 1 tool, depth 0 |
| Failure codes | every code used in a reference is defined in a failure table | pass — 84 codes |
| Synthetic identifiers | every prose token resolves through a shipped fixture | pass — 23 tokens / 29 fixture identities; 16 vertical-slice step tokens |
| Forbidden terms | no source-product, harness, or vendor model names | pass |
| Credential-shaped strings | none | pass |
| Tables well-formed | uniform column counts | pass |

Result: **57 of 57 checks passed**, exit code 0. Offline fixture tests: **10 of 10 passed**, exit
code 0.

Commands, from the package root:

```bash
python3 scripts/check_package.py
python3 scripts/test_package.py
```

Both are local, standard-library only, read only this directory, and need no network, provider, or
runtime. A pass is fixture-level evidence: it does not exercise a server, a storage backend, a
browser, or an MCP transport.
