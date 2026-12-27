# MCP and tool policy

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: —
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it.

**Use when:** designing a tool registry, MCP discovery, tool invocation, transport
authentication, approval gates, credential injection, or usage audit.

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[storage and artifacts](storage-and-artifacts.md),
[runtime and delegation](runtime-and-delegation.md).

**Example used throughout:** the synthetic customer-support workbench. A case-tools MCP server
exposes `lookup_ticket`, `write_note`, and `send_reply`. The coordinator run may read, draft, and
propose an external reply. All data is synthetic.

---

## 1. One registry, explicit effects

Every callable capability, whether in-process, over internal HTTP, or from an external MCP
server, appears once in a typed registry. A function signature is not a policy declaration.

### Tool descriptor

| Field | Required | Meaning |
|---|---|---|
| `tool_id` | yes | Stable namespaced ID: `<server_id>.<tool_name>` |
| `server_id` | yes | Registered server or module identity |
| `tool_version` | yes | Immutable descriptor version |
| `title`, `description` | yes | Human- and model-readable, no secrets |
| `input_schema` | yes | JSON Schema, with `additionalProperties: false` where practical |
| `output_schema` | yes | JSON Schema for the bounded result |
| `effects` | yes | Non-empty subset of `read`, `write`, `external_side_effect`, `destructive`, `costly` |
| `required_scopes` | yes | Explicit scopes/capabilities needed to call |
| `approval_policy` | yes | `none`, `per_call`, or `per_run` |
| `data_class` | yes | `public`, `internal`, `confidential`, or `restricted` |
| `timeout_ms` | yes | Hard upper bound |
| `idempotent` | yes | Whether a retry with the same key is safe |
| `deprecated_at` | no | Set before removal; never silently reuse the ID |

Rules:

1. `effects` drives policy. A tool that changes state must declare `write` or
   `external_side_effect`; a tool that can delete or publish must declare `destructive` or
   `external_side_effect` explicitly. There is no "infer from the verb in the name".
2. `tool_id` is stable. Renaming a tool creates a new ID and deprecates the old one; in-flight
   runs keep the version they resolved.
3. The registry has a monotonic `catalog_version`. Discovery and invocation record the
   `catalog_version` used, so a policy decision can be reproduced.
4. A descriptor without `input_schema` or `output_schema` is not registered. An unvalidated tool
   cannot be called.
5. A tool that executes arbitrary code is out of scope for this contract. Do not add a generic
   "run command" or "evaluate expression" tool and call it read-only.

---

## 2. Discovery is filtered, not merely hidden in the UI

Tool discovery (`tools/list`) returns only tools the current actor can actually use in the
current workspace and `run_mode`. Discovery is a policy surface, not a catalog dump.

Filters applied in order:

1. **Tenant:** only servers and tools enabled for `tenant_id`.
2. **Workspace:** only tools allowed in this `workspace_id`; a tool bound to another workspace
   is never listed.
3. **Actor and role:** the role must satisfy the tool's `required_scopes`.
4. **Mode:** `run_mode` must permit the effect. A read-only run never sees a mutating tool.
5. **Ceiling:** `tool_id` must be in the binding's `capability_ceiling` and the worker
   manifest's `allowed_tool_ids`.
6. **Approval:** a tool requiring approval may still be listed, marked
   `approval_policy = per_call`, because the actor can use it after approval. A tool the actor
   can never use is omitted.

Deny-by-default rules:

- No registry entry means no call. There is no "allow all read tools" or wildcard scope for
  ordinary actors.
- A tool hidden by scope, role, workspace, or ceiling is indistinguishable from a tool that does
  not exist. A direct call returns `TOOL_NOT_FOUND`, not `TOOL_NOT_ALLOWED`, to avoid leaking
  the catalog. Operators still see the precise reason in the audit record, for example
  `SCOPE_MISSING`; client-visible codes and audit reason codes are allowed to differ in
  specificity, but the client code must not confirm existence.
- A tool that is visible but requires approval returns `APPROVAL_REQUIRED` when called without
  one.
- Discovery must not return tool descriptions from another tenant, another workspace, or a
  server the tenant has not enabled.
- A tool removed from the registry disappears from discovery immediately. An in-flight call
  that already resolved a pinned `tool_version` may finish only if policy allows; otherwise it
  fails `TOOL_DEPRECATED`.

---

## 3. Invocation path

Every invocation follows the same ordered checks. A failure at any step stops the call; it does
not fall through to a looser rule.

1. **Bind:** verify the binding (`binding_id`, issuer, signature, expiry, tenant, actor,
   workspace, session, run).
2. **Resolve:** find `tool_id` and `tool_version` in the registry at the recorded
   `catalog_version`.
3. **Authorize:** check tenant enablement, workspace policy, role, run_mode, `required_scopes`, and
   `capability_ceiling`.
4. **Approve:** if `approval_policy` requires it, verify a valid `approval_id` bound to this
   `tool_id`, `arguments_hash`, `run_id`, and actor.
5. **Budget:** reserve a tool call and any declared cost unit. Check `timeout_ms`.
6. **Inject:** obtain scoped credentials from the broker. Never accept credentials in arguments.
7. **Execute:** call the transport with a bounded payload and a `tool_call_id`.
8. **Validate:** validate the result against `output_schema` and enforce size limits.
9. **Record:** append the tool-call record and a redacted audit entry.
10. **Return:** hand the validated result to the runtime; the model narrates it.

Arguments that claim identity are not authority:

- `tenant_id`, `workspace_id`, `actor_id`, `owner`, `run_id`, and `session_id` are injected from
  the binding. If the caller supplies one and it differs, the call fails with
  `BINDING_MISMATCH`; the server does not silently overwrite a mismatched value and proceed.
- A model-supplied `path`, `query`, or `recipient` is data, not identity. It is still validated
  against schema and workspace rules.
- A tool must not accept a raw credential, token, or private key as an argument. If it does, the
  descriptor is rejected at registration.

### Tool-call record

| Field | Meaning |
|---|---|
| `tool_call_id` | `call_<opaque>`; stable in live and replay |
| `run_id`, `session_id`, `workspace_id`, `tenant_id` | Scope |
| `actor_id` | Accountable actor |
| `tool_id`, `tool_version`, `catalog_version` | Exact resolution |
| `arguments_hash` | Hash of canonicalized arguments |
| `started_at`, `ended_at` | RFC 3339 UTC |
| `call_status` | `requested`, `running`, `succeeded`, `failed`, `denied`, `cancelled` |
| `error_code` | Stable failure code when not successful |
| `effects` | Effect classes applied by this call |
| `approval_id` | Present when approval was required |
| `result_ref` | Bounded result reference or artifact `artifact_id` |
| `redacted_args` | Policy-safe argument summary, never raw secrets |

Retries reuse the same `tool_call_id` only when the tool is `idempotent = true` and the runtime
intentionally retries the same logical call. A new attempt otherwise receives a new
`tool_call_id` and counts toward the budget.

---

## 4. Transport authentication

Transport is not authority. The binding is checked on every transport.

| Transport | Authentication | Authority source | Notes |
|---|---|---|---|
| In-process / stdio | Process identity plus inherited binding; no network listener | Signed binding passed in-process | Convenient for a local runtime; still fails closed without a binding |
| Internal HTTP | Service authentication (mTLS or scoped service token) plus signed binding | Verified binding record | Network location, pod identity, or a shared secret is not a workspace role |
| External MCP server (outbound) | Per-server credential from the broker, scoped to tenant and tool set | Binding plus server trust tier | Read-only by default; mutating calls require explicit policy and approval |
| External MCP client (inbound) | Bearer token or OAuth with explicit scopes | Token scopes plus owner injection | Owner/tenant from the token; a mismatched explicit owner is rejected |
| Browser / UI | Session authentication to the gateway | Gateway-minted binding | The browser never talks to a tool server with workspace authority directly |

Rules:

- A service token proves a service, not a user. It never carries a user's workspace role unless
  the request also carries a valid binding for that user and workspace.
- An internal network path is not authentication. Do not trust `X-Workspace-Id` merely because
  it arrived from inside the cluster.
- An external client token may act only as the owner who minted it. Supplying another
  `owner`/`actor_id` returns `BINDING_MISMATCH`.
- TLS is required for any tool transport that crosses a host boundary. Certificate validation
  is on; insecure skip-verify is not a supported deployment mode.

---

## 5. Effects, approvals, and credentials

### Effect policy defaults

| `effects` contains | Default approval | Default exposure |
|---|---|---|
| `read` | `none` | Visible to roles with the scope |
| `write` | `per_call` when overwrite/delete is possible, otherwise `per_run` | Editor and above |
| `external_side_effect` | `per_call` | Explicit grant only; never default-on |
| `destructive` | `per_call` | Owner or explicit operator grant |
| `costly` | `per_run` plus a budget cap | Visible only with a cost allowance |

An approval is a separate record, not a boolean in the tool arguments.

| Field | Meaning |
|---|---|
| `approval_id` | `appr_<opaque>` |
| `tenant_id`, `workspace_id`, `actor_id`, `run_id` | Scope |
| `tool_id`, `tool_version` | Approved capability |
| `arguments_hash` | Exact arguments approved |
| `approval_status` | `pending`, `approved`, `rejected`, `expired`, `consumed` |
| `approved_by_actor_id` | Human or policy that approved |
| `created_at`, `expires_at` | Validity |
| `single_use` | True for `per_call` |

Rules:

- Approval is bound to the exact `arguments_hash`. Changing an argument invalidates it with
  `APPROVAL_MISMATCH`.
- A `per_call` approval is single-use. Reuse returns `APPROVAL_CONSUMED`.
- An expired approval returns `APPROVAL_EXPIRED`; the run moves to `waiting_approval` or fails,
  per its manifest.
- A denied approval fails the suspended call with `APPROVAL_REJECTED` and is a `deny` audit
  decision, not a silent no-op.
- The approver sees the tool, a redacted argument summary, the effect, and the destination. They
  do not see secrets.
- An agent cannot approve its own high-impact action. A policy engine may auto-approve only
  within a pre-declared, auditable rule.

### Credentials

- Credentials live in a broker, scoped to tenant, server, and tool. They are injected at call
  time and never placed in prompts, tool arguments, logs, artifacts, or workspace files.
- Tokens are short-lived and audience-restricted. A tool server receives only the credential for
  the operation it is performing.
- A tool result that contains a secret is a descriptor bug. The gateway redacts known secret
  shapes before the result reaches the model.
- Rotating a credential does not require changing a tool descriptor; the broker resolves the
  current value at call time.

---

## 6. External MCP sharing

External MCP servers are shared infrastructure; access to a server is not access to every
tenant's data through it.

Rules:

1. Register a server per `server_id` with an explicit tenant allow-list and trust tier. A server
   enabled for one tenant is not automatically enabled for another.
2. Outbound calls are read-only by default. A mutating capability requires an explicit registry
   entry, an approval policy, and a workspace policy that allows it.
3. Do not share a single upstream credential across tenants. If the upstream cannot scope by
   tenant, the server is not eligible for multi-tenant use.
4. A tool result is filtered and redacted before it leaves the tenant boundary. Do not return
   another tenant's rows because the upstream API ignored a filter.
5. Inbound external clients receive only the tools in their token's scopes. A token scoped to
   `read` never discovers or calls a `write` tool, even if the underlying catalog contains it.
6. Server health, version, and catalog changes are recorded. A server that fails schema
   validation is disabled for new calls; in-flight calls fail with `UPSTREAM_SCHEMA_INVALID`.
7. Do not proxy arbitrary URLs or arbitrary MCP servers from a user-supplied address. The
   server registry is curated and reviewed.

---

## 7. Audit: useful, redacted, append-only

Every policy decision and every invocation produces an audit record. Audits answer "who did
what, under which authority, and what happened" without storing the sensitive payload.

| Field | Meaning |
|---|---|
| `audit_id` | `aud_<opaque>`; unique, append-only |
| `tenant_id`, `workspace_id` | Scope |
| `actor_id`, `actor_type` | Accountable principal |
| `run_id`, `session_id`, `tool_call_id` | Correlation |
| `tool_id`, `tool_version` | Capability |
| `policy_decision` | `allow`, `deny`, or `require_approval` |
| `reason_code` | Stable code, e.g. `SCOPE_MISSING` |
| `approval_id` | When applicable |
| `redacted_args` | Safe summary; secrets and bodies replaced |
| `result_summary` | Status, row count, byte count, or error class |
| `created_at` | RFC 3339 UTC |
| `retention_class` | How long the record is kept |

Redaction rules:

- Replace secrets, tokens, passwords, card numbers, and private keys with a typed marker such as
  `[REDACTED:credential]`. Never log the value, even truncated.
- Replace free-text bodies (email body, note content, customer message) with
  `[REDACTED:body]` plus a length. Store a content hash if correlation is needed.
- Keep identifiers needed for investigation (`tool_id`, `run_id`, `workspace_id`,
  `policy_decision`), but not the full prompt or the model's private reasoning.
- Redact before writing, not at read time. A secret that reached the audit store is already
  leaked.
- Audit reads are themselves authorized and audited. A workspace editor sees their own actions;
  an owner sees workspace policy events; an operator sees cross-workspace security events under
  break-glass.
- Audit records are append-only. Correction is a new record referencing the old `audit_id`, not
  an update.
- Retention is explicit per `retention_class`; deleting audit rows requires an operator action
  and its own audit record.

---

## 8. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| Tool not in registry or hidden by policy | `TOOL_NOT_FOUND` | No execution; non-enumerating |
| Required scope absent (audit reason; client sees `TOOL_NOT_FOUND` for a hidden tool) | `SCOPE_MISSING` | No execution; audit |
| Tool disabled for tenant/workspace | `TOOL_DISABLED` | No execution |
| Tool deprecated after resolution | `TOOL_DEPRECATED` | Stop; suggest replacement |
| Input fails schema | `INPUT_SCHEMA_INVALID` | No execution; return bounded errors |
| Output fails schema | `OUTPUT_SCHEMA_INVALID` | Mark call failed; do not trust result |
| Approval required but absent | `APPROVAL_REQUIRED` | Suspend or reject per policy |
| Approval rejected by the approver | `APPROVAL_REJECTED` | No execution; the suspended call fails; `deny` audit row |
| Approval args differ | `APPROVAL_MISMATCH` | No execution |
| Approval expired | `APPROVAL_EXPIRED` | No execution; re-request |
| Approval reused | `APPROVAL_CONSUMED` | No execution |
| Binding tenant/workspace mismatch | `BINDING_MISMATCH` | No execution; audit |
| Policy or registry unavailable | `POLICY_UNAVAILABLE` | Fail closed; no execution |
| Tool timeout | `TIMEOUT` | Cancel call; record partial usage |
| Upstream error | `UPSTREAM_ERROR` | No retry unless `idempotent` and budget allows |
| Upstream schema changed | `UPSTREAM_SCHEMA_INVALID` | Disable tool for new calls; alert |
| Call exceeds budget | `BUDGET_EXCEEDED` | No execution or stop mid-call; record usage |
| Credential unavailable | `CREDENTIAL_UNAVAILABLE` | No execution; do not fall back to a shared secret |

A denied call is never retried automatically with broader scope. A failed call is never reported
to the model as a successful empty result.

---

## 9. Acceptance check

**Setup**

- Tenant `t_acme`, workspace `ws_cs_1042`, actor `usr_editor_bo` (editor), viewer
  `usr_viewer_cy`.
- Registry `catalog_version = 7` with:
  - `case-tools.lookup_ticket` — `effects = ["read"]`, scope `case.read`, no approval.
  - `case-tools.write_note` — `effects = ["write"]`, scope `case.write`, `per_call` approval.
  - `case-tools.send_reply` — `effects = ["external_side_effect"]`, scope `case.reply`,
    `per_call` approval.
- An external client token with scope `case.read` only.

**Checks**

1. As `usr_viewer_cy`, list tools. Expect only `lookup_ticket`; `write_note` and `send_reply`
   are absent, not shown disabled.
2. As `usr_viewer_cy`, call `write_note` by ID. Expect `TOOL_NOT_FOUND`, no write, and an audit
   `deny` with `SCOPE_MISSING`.
3. As `usr_editor_bo`, call `write_note` without approval. Expect `APPROVAL_REQUIRED` and no
   mutation.
4. Approve the exact arguments, then call with one changed field. Expect `APPROVAL_MISMATCH` and
   no mutation.
5. Approve again and call successfully. Expect `call_status = succeeded`, a `tool_call_id`, and
   an audit `allow` whose `redacted_args` contains no note body.
6. Reuse the consumed approval. Expect `APPROVAL_CONSUMED`.
7. Call `send_reply` with an `actor_id` argument for `usr_owner_ana`. Expect `BINDING_MISMATCH`
   and no send.
8. Call `send_reply` with a `workspace_id` of `ws_cs_1043`. Expect `BINDING_MISMATCH` and no
   send; confirm nothing was created in either workspace.
9. Use the external read-only token to list tools. Expect no `write_note` or `send_reply`; a
   direct call returns `TOOL_NOT_FOUND`.
10. Stop the registry service and call any tool. Expect `POLICY_UNAVAILABLE`, no execution, and
    no fallback to a cached allow.
11. Make the tool return a payload that fails `output_schema`. Expect `OUTPUT_SCHEMA_INVALID`,
    no result handed to the model as trusted, and no artifact created.
12. Put a synthetic credential in an argument. Confirm registration rejects the descriptor or
    the gateway redacts it; no credential appears in the audit row, logs, or artifact.
13. Inspect audit rows for checks 1–12. Expect `audit_id`, `actor_id`, `workspace_id`,
    `tool_id`, `tool_call_id`, `policy_decision`, `reason_code`, `redacted_args`, and
    `result_summary`. Confirm no tokens, note bodies, or reply bodies are present.
14. Compare live and replay tool-call records for one run. Expect identical `tool_call_id`,
    `tool_id`, `arguments_hash`, and `call_status`; replay performs no second invocation.

**Pass criteria**

- Discovery and invocation apply the same filters; hidden tools do not leak.
- Every mutating or external call is explicitly approved and bound to exact arguments.
- No call can change actor, tenant, or workspace through arguments.
- Registry or policy failure denies rather than allows.
- Audits are complete enough to reconstruct the decision and redacted enough to contain no
  secrets or free-text bodies.
