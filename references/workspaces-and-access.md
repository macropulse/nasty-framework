# Workspaces and access

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: trusted-binding.v1 · templates: —
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it.

**Use when:** designing workspace ownership, membership, grants, revocation, or any path that
decides whether an actor may read or change workspace state.

**Related contracts:** [storage and artifacts](storage-and-artifacts.md),
[runtime and delegation](runtime-and-delegation.md), [MCP and tool policy](mcp-and-policy.md).

**Example used throughout:** a synthetic customer-support workbench. Tenant `t_acme`, shared
workspace `ws_cs_1042` (the "Customer Support Case" workspace), owner `usr_owner_ana`, editor
`usr_editor_bo`, viewer `usr_viewer_cy`. A second shared workspace `ws_cs_1043` belongs to
`usr_owner_dee`. All identifiers are synthetic.

---

## 1. What a workspace owns

A workspace is the durable authorization and ownership container for:

- files and their versions;
- sessions, runs, and run history references;
- artifact metadata and publication records;
- memberships, grants, and workspace policy settings;
- workspace-scoped audit references.

A workspace does **not** own:

- actor identity, credentials, or profile data (identity store owns these);
- a user's private memory or personal integrations (identity store owns these);
- provider accounts, model routing, or secrets (secret broker owns these);
- another workspace's files, history, or audit rows.

Canonical ownership rules:

1. `tenant_id` owns workspaces 1:N. Every workspace-scoped row carries both `tenant_id` and
   `workspace_id`; queries must constrain on both. There is no ambient "current tenant".
2. Exactly one `owner_actor_id` exists per workspace. Ownership transfer is an explicit
   two-step operation: the current owner nominates, the nominee accepts, and both steps are
   audited. A workspace is never ownerless; if the owner is deactivated, an operator must
   transfer ownership before the workspace can be administered.
3. A workspace is `personal` (one actor, sharing disabled) or `shared` (explicit memberships
   only). Changing `workspace_kind` is an owner action with an audit entry.
4. Membership in a workspace grants nothing outside that workspace. It never grants access to
   another member's private memory, personal workspace, credentials, or integrations.
5. UI selection is a projection, not an authorization fact. The server must not infer authority
   from "the workspace the browser last opened".

---

## 2. Stable identifiers

Names in this table are used unchanged in the storage, runtime, and MCP references.

| Field | Meaning | Format / rule |
|---|---|---|
| `tenant_id` | Top-level isolation boundary | Opaque stable string, never reused |
| `workspace_id` | Durable workspace identity | `ws_<opaque>`; stable across rename |
| `workspace_kind` | Sharing posture | `personal` or `shared` |
| `owner_actor_id` | Single accountable owner | `actor_id` of the owner |
| `actor_id` | Authenticated principal | `usr_…`, `svc_…`, `job_…`; stable |
| `actor_type` | Principal class | `user`, `service`, or `job` |
| `session_id` | Conversation/session binding | `sess_<opaque>`; one live session per binding |
| `run_id` | One execution of an agent | `run_<opaque>`; stable across reconnect |
| `binding_id` | One verified request/run binding | `bnd_<opaque>`; never reused |
| `grant_id` | One direct access grant | `grant_<opaque>` |
| `link_id` | One redeemable share link | `link_<opaque>` |
| `publication_id` | One frozen publication | `pub_<opaque>` |
| `file_id` | Stable file identity | `file_<opaque>`; unchanged by rename |
| `version_id` | One content version | `ver_<opaque>`; immutable |
| `artifact_id` | One typed result | `art_<opaque>`; stable in live and replay |
| `audit_id` | One audit record | `aud_<opaque>`; append-only |
| `created_at`, `updated_at` | Record timestamps | RFC 3339 UTC |
| `expires_at`, `revoked_at` | Temporal authority | RFC 3339 UTC; `revoked_at` is terminal |

Rules:

- Identifiers are generated server-side from a CSPRNG or monotonic ULID; clients may propose a
  display name but never an identity.
- An identifier is never reused after deletion or revocation. A resurrected object receives a
  new identity and may reference its predecessor through `supersedes_id`-style fields where the
  owning contract defines one.
- IDs are treated as opaque. Parsing meaning out of an ID (for example, tenant prefix) is not
  an authorization check.

---

## 3. Trusted actor, workspace, session, and child binding

### 3.1 The binding record

After authentication, the gateway mints a binding for the request or run. The server accepts
authority only from this record, delivered over a channel the server can authenticate (signed
header, service token plus signature, or in-process call). The record contains:

| Field | Required | Meaning |
|---|---|---|
| `binding_id` | yes | Unique binding identity |
| `tenant_id` | yes | Tenant derived from authentication |
| `actor_id` | yes | Authenticated actor |
| `actor_type` | yes | `user`, `service`, or `job` |
| `workspace_id` | yes for workspace calls | Explicitly selected and authorized workspace |
| `session_id` | yes for conversational runs | Session being continued |
| `run_id` | yes for runtime calls | Run or child run |
| `parent_run_id` | child runs only | Parent run that authorized the child |
| `run_mode` | yes | `interactive`, `job`, or `delegated` |
| `role` | yes | Effective role at issue time: `owner`, `editor`, or `viewer` |
| `capability_ceiling` | yes | Explicit set of allowed `tool_id` values and limits |
| `issued_at`, `expires_at` | yes | Short validity window |
| `binding_status` | yes | `active`, `expired`, or `revoked` |
| `issuer` | yes | Gateway identity that minted the binding |

The server verifies issuer, signature, expiry, tenant, and that the claimed `workspace_id` and
`session_id` still exist and are still authorized. Verification happens **before** any file,
history, event-stream, tool, or dispatch read.

### 3.2 What is not authority

None of the following may establish or widen authority:

- a `workspace_id`, `tenant_id`, `actor_id`, or `owner` value in a tool argument;
- a system prompt, user prompt, or "the user said so" instruction;
- a client-supplied header, cookie, or local-storage value;
- the process working directory or a mounted path;
- the most recently active session, the newest session, or "the only session that looks
  plausible";
- a cached binding from an earlier request that has since expired;
- the fact that an actor is a platform administrator.

An explicit `workspace_id` argument is allowed only when it equals the binding value. A
mismatch is a failure, not a switch. This is the core difference from a recency resolver: the
contract has **no recency fallback**. If a binding is missing, ambiguous, or stale, workspace
calls fail closed even when exactly one workspace was recently touched.

### 3.3 Child binding

A child run receives its own binding. It must:

- repeat `tenant_id`, `actor_id`, and `workspace_id` from the parent unchanged;
- set `parent_run_id` to the parent's `run_id`;
- use `run_mode = delegated`;
- carry a `capability_ceiling` that is a strict subset of the parent's remaining ceiling;
- expire no later than the parent binding.

A child binding that widens workspace, role, tenant, or capability is rejected with
`BINDING_MISMATCH` before dispatch. Delegation never creates a new actor and never changes the
accountable actor.

### 3.4 Jobs and service principals

Jobs use `actor_type = job` with an explicit, narrow `capability_ceiling` and an idempotency
key. A job may write only in workspaces it was explicitly granted; it may not impersonate a
user or inherit a user's session. Service principals are scoped per integration and per tenant;
a shared service credential is not proof of a workspace role.

### 3.5 Caching and lifetime

An authorization decision may be cached only:

- for the lifetime of the binding;
- keyed by `binding_id` plus resource identity;
- invalidated immediately on revocation, role change, or workspace deletion.

No cache may outlive the run or cross sessions. If the cache cannot be invalidated reliably,
re-check on every mutating call.

---

## 4. Roles and the permission matrix

Roles are workspace-relative. They are not global, not tenant-wide, and not inferred from
workspace kind.

| Action | `owner` | `editor` | `viewer` |
|---|---|---|---|
| List/read files and artifacts | yes | yes | yes |
| Read run history and events | yes | yes | yes |
| Write/rename/delete files | yes | yes | no |
| Start a mutating run | yes | yes | no |
| Start a read-only run | yes | yes | yes |
| Delegate a child run | yes | yes, within own ceiling | no |
| Create/inspect publications | yes | yes, only own drafts | no |
| Approve a publication | yes | no by default | no |
| Invite/remove members, change roles | yes | no | no |
| Transfer ownership / delete workspace | yes | no | no |
| Read audit records | yes | own actions only | own actions only |
| Export workspace | yes | no by default | no |

Notes:

- `editor` may not grant a role higher than `editor`, and a delegated grant may not exceed the
  grantor's effective role.
- `viewer` may run read-only analysis if the workspace policy allows it; the run binding's
  `capability_ceiling` must contain only tools with `effects = ["read"]`.
- Platform administration is a separate, break-glass capability. It requires an explicit
  operator grant, a reason, a time limit, and an audit record; it is never implicit in a
  workspace role.

---

## 5. Direct grants, delegated grants, and revocation

### 5.1 Direct grants

Start with direct grants. A grant record contains:

| Field | Meaning |
|---|---|
| `grant_id` | Unique grant |
| `tenant_id`, `workspace_id` | Scope |
| `grantee_actor_id` | Who receives access |
| `role` | `owner`, `editor`, or `viewer` |
| `granted_by_actor_id` | Accountable grantor |
| `created_at`, `expires_at` | Validity |
| `revoked_at` | Terminal revocation time |
| `grant_status` | `active`, `revoked`, or `expired` |
| `parent_grant_id` | Null for direct grants; set only for delegated grants |

Effective role is the maximum active role across the actor's grants. The owner is implicit and
does not need a grant row. Absence of a grant means no access, not viewer access.

### 5.2 Delegated grants (optional)

Delegated grant graphs are optional. If implemented:

- a grant may name `parent_grant_id`;
- the effective role of a delegated grant is the minimum of its declared role and every ancestor
  grant's role;
- grant cycles are rejected with `GRANT_CYCLE`;
- delegation depth is capped by workspace policy; exceeding it returns `GRANT_DEPTH_EXCEEDED`;
- revoking an ancestor revokes every descendant for new checks, without rewriting history;
- a grantor may never delegate a role above their own effective role (`ROLE_ESCALATION`).

### 5.3 Revocation semantics

Revocation is effective for **new** authorization checks immediately after the record commits.

- An in-flight run re-checks authority on its next tool call and on every resource read. If the
  grant is gone, the call fails with `GRANT_REVOKED` and the run enters `failed` with that
  reason. It does not silently continue with cached rights.
- An open event stream is closed with `GRANT_REVOKED`; the client must not keep rendering
  previously fetched privileged data as if it were live.
- Removing a member does not delete their historical messages or audit rows. It removes future
  access and hides the workspace from their listing.
- Revocation cannot claw back bytes a user already downloaded. The contract should say this
  plainly instead of implying perfect recall.

### 5.4 Share links

A share link is a redeemable invitation, not a membership and not a publication.

- Fields: `link_id`, `workspace_id`, `role`, `created_by_actor_id`, `expires_at`, `max_uses`,
  `used_count`, `revoked_at`.
- Redeeming a valid link creates a normal direct grant; the link itself never becomes the
  principal.
- Revoking a link stops future redemptions. It does not automatically revoke grants already
  created by that link; those are revoked separately.
- A link never grants access to publications, audit records, or another member's private data.

### 5.5 Frozen publication

Publishing is separate from membership. A publication is an immutable, redacted copy of a
specific artifact revision, identified by `source_artifact_id` and `source_content_hash`.

| Field | Meaning |
|---|---|
| `publication_id` | Unique publication |
| `source_artifact_id` | Exact artifact identity of the source |
| `source_content_hash` | Hash of the source artifact payload |
| `content_hash` | Hash of the frozen bytes |
| `redaction_profile` | Named, reviewable redaction policy |
| `created_by_actor_id` | Accountable publisher |
| `created_at`, `expires_at` | Validity |
| `revoked_at` | Terminal revocation |
| `publication_status` | `draft`, `published`, `revoked`, or `expired` |

Rules:

1. Preview the redacted output and require explicit approval before `published` status.
2. A published reader receives only the frozen bytes. They do not gain a grant, a session, a
   live file handle, or any access to the source workspace.
3. Later edits to the source do not change the publication. A new publication is required.
4. Revocation blocks new fetches. It cannot retract copies already downloaded; state that in
   the UI and the policy.
5. A publication of a publication is forbidden. Re-publish from a source artifact with a new
   redaction review.
6. Expired or revoked publications return `PUBLICATION_EXPIRED` or `PUBLICATION_REVOKED`, not a
   stale cached body.

---

## 6. Enforcement on every surface

Authorization is not a router middleware that runs once. Every surface repeats the same
checks: tenant match, workspace match, actor binding, role/capability, and resource state.

| Surface | Checks before returning data or acting |
|---|---|
| File list/read/write | Binding + role + path containment + file state |
| Artifact fetch | Binding + role + artifact's workspace + artifact status |
| Run history | Binding + role + run belongs to session/workspace |
| Event stream | Binding + role + stream belongs to run/workspace; re-check on resume |
| Tool discovery | Binding + role + run_mode + ceiling; omit tools the actor cannot use |
| Tool invocation | Binding + role + ceiling + scope + approval + budget |
| Child dispatch | Parent binding + role + `may_delegate` + child ceiling strict subset |
| Export | Owner/editor-with-export + explicit confirmation + credential scan |
| Publication read | Publication token/ID only; never the source workspace binding |

If a surface cannot perform the check (policy service unavailable, binding unverifiable), it
fails closed with `POLICY_UNAVAILABLE`. It does not fall back to "allow" or "use the previous
decision".

**The one fail-open exception.** Retrieval of an actor's optional guidance memory pack may
degrade to "no guidance applied" when the pack is unavailable
([context and extensions](context-and-extensions.md) §2, rule 5). The exception is limited to
guidance text placed in a prompt. It never covers binding verification, identity, authenticated
actor, role, workspace, capability ceiling, approval, or any read or write of workspace state,
and a failed pack never lets a call that this section would deny proceed.

---

## 7. Failure behavior

All failures are explicit, non-silent, and audited with a reason code. The client receives a
stable code; the human sees a plain explanation.

| Condition | Code | Effect |
|---|---|---|
| No binding on a workspace call | `BINDING_MISSING` | Reject before read/write; no fallback |
| Binding workspace differs from argument | `BINDING_MISMATCH` | Reject; never switch workspace |
| Binding past `expires_at` | `BINDING_EXPIRED` | Reject; require re-authentication |
| Binding issuer/signature not trusted | `BINDING_UNTRUSTED` | Reject; audit security event |
| Binding revoked mid-run | `BINDING_REVOKED` | Stop run; close streams; no further tool calls |
| Workspace absent in tenant | `WORKSPACE_NOT_FOUND` | Do not reveal another tenant's workspace |
| Workspace exists but actor has no role | `WORKSPACE_FORBIDDEN` | Reject; audit |
| Role too low for action | `ROLE_INSUFFICIENT` | Reject; audit; no partial write |
| Grant revoked | `GRANT_REVOKED` | Reject; run fails; stream closes |
| Grant would exceed grantor role | `ROLE_ESCALATION` | Reject; audit |
| Delegated grant cycle/depth | `GRANT_CYCLE`, `GRANT_DEPTH_EXCEEDED` | Reject; audit |
| Share link expired/exhausted/revoked | `LINK_EXPIRED`, `LINK_EXHAUSTED`, `LINK_REVOKED` | No grant created |
| Publication expired/revoked | `PUBLICATION_EXPIRED`, `PUBLICATION_REVOKED` | No body returned |
| Policy service unavailable | `POLICY_UNAVAILABLE` | Fail closed; no action |

Cross-tenant probes must be indistinguishable from "not found" where possible. Do not confirm
the existence of another tenant's workspace through a different error code.

---

## 8. Acceptance check

Run this against two synthetic workspaces in the same tenant plus one workspace in a second
tenant. Do not use production data.

**Setup**

- Tenant `t_acme`: shared workspace `ws_cs_1042` with owner `usr_owner_ana`, editor
  `usr_editor_bo`, viewer `usr_viewer_cy`; shared workspace `ws_cs_1043` with owner
  `usr_owner_dee`.
- Tenant `t_other`: workspace `ws_other_9` with owner `usr_other_zed`.
- A file `notes/support-case.md` exists in `ws_cs_1042`.

**Checks**

1. As `usr_editor_bo`, read and write `notes/support-case.md`. Expect success; metadata records
   `actor_id = usr_editor_bo` and the current `workspace_id`.
2. Send the same write with an argument `workspace_id = ws_cs_1043` while the binding says
   `ws_cs_1042`. Expect `BINDING_MISMATCH` and confirm no bytes or metadata were written to
   `ws_cs_1043`.
3. Remove the binding and retry. Expect `BINDING_MISSING`, even if `ws_cs_1042` was the most
   recently used workspace.
4. Expire the binding and retry. Expect `BINDING_EXPIRED`.
5. As `usr_viewer_cy`, read the file (success) and attempt a write (`ROLE_INSUFFICIENT`).
6. As `usr_viewer_cy`, attempt to invite a member (`ROLE_INSUFFICIENT`) and to read the
   workspace audit log beyond their own actions (denied).
7. Revoke `usr_editor_bo`'s grant while a session is open. Expect the next read/write to fail
   with `GRANT_REVOKED` and the open stream to close with the same code.
8. Create a publication from an artifact in `ws_cs_1042`; fetch it as an actor with no workspace
   grant. Expect success only through `publication_id`; fetching the source `artifact_id`
   directly returns `WORKSPACE_FORBIDDEN`.
9. Revoke the publication and fetch it again. Expect `PUBLICATION_REVOKED`.
10. Use a binding for `t_other` with `workspace_id = ws_cs_1042`. Expect `WORKSPACE_NOT_FOUND`
    or an equally non-revealing denial, never a successful read and never a different error that
    confirms the workspace exists.
11. Restart the policy service and repeat step 3 with a recently active session in
    `ws_cs_1043`. Expect the same `BINDING_MISSING`; confirm no recency-based resolution occurs.
12. Inspect audit rows for checks 2–10. Expect one record per denial with `audit_id`,
    `actor_id`, `workspace_id`, `policy_decision = deny`, a reason code, and redacted arguments.
    No credentials or full file bodies appear.

**Pass criteria**

- Every failure produced no write and no cross-workspace read.
- No check succeeded because of recency, a client-supplied workspace, or a prompt directive.
- Revocation affected the next check without a restart.
- A publication reader never obtained source-workspace access.
- Audit rows exist for both allowed and denied decisions, with stable, redacted fields.
