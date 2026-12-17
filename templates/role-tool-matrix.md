# Role and tool matrix

Copy this file per product, replace the synthetic rows, and keep the checks at the bottom. Roles
are workspace-relative; tool reach is an intersection, never a union.

**Synthetic baseline:** tenant `t_acme`, workspace `ws_cs_1042`, owner `usr_owner_ana`, editor
`usr_editor_bo`, viewer `usr_viewer_cy`. Tools from the reference registry at
`catalog_version = 7`: `case-tools.lookup_ticket` (read), `case-tools.write_note` (write,
`per_call` approval), `case-tools.send_reply` (external side effect, `per_call` approval).

## 1. Workspace actions by role

| Action | `owner` | `editor` | `viewer` |
|---|---|---|---|
| List/read files and artifacts | yes | yes | yes |
| Read run history and events | yes | yes | yes |
| Write/rename/delete files | yes | yes | no |
| Start a mutating run | yes | yes | no |
| Start a read-only run | yes | yes | yes |
| Delegate a child run | yes | within own ceiling | no |
| Create/inspect publications | yes | own drafts only | no |
| Approve a publication | yes | no | no |
| Invite/remove members, change roles | yes | no | no |
| Transfer ownership / delete workspace | yes | no | no |
| Read audit records | yes | own actions only | own actions only |
| Export workspace | yes | no by default | no |

## 2. Tool effects by role

`effects` is declared per tool descriptor. The table states the default exposure; an explicit
grant or approval may narrow it, never widen it.

| Tool effect | `owner` | `editor` | `viewer` | Default approval |
|---|---|---|---|---|
| `read` | visible | visible | visible | `none` |
| `write` (create only) | visible | visible | hidden | `per_run` |
| `write` (overwrite/delete) | visible | visible | hidden | `per_call` |
| `external_side_effect` | visible with grant | visible with grant | hidden | `per_call` |
| `destructive` | visible with grant | hidden | hidden | `per_call` |
| `costly` | visible with allowance | visible with allowance | hidden | `per_run` + budget cap |

Invariants:

- A `viewer` run may only receive a ceiling of `read` tools.
- A hidden tool answers `TOOL_NOT_FOUND`; `SCOPE_MISSING` stays in the audit reason code.
- Approval names `tool_id`, `tool_version`, `run_id`, and `arguments_hash`; a changed argument is
  `APPROVAL_MISMATCH`, a reused single-use approval is `APPROVAL_CONSUMED`.

## 3. Worker tools by role

| Worker | `may_delegate` | `max_depth` | Allowed tools | Model policy |
|---|---|---|---|---|
| `support.coordinator` | true | 2 | `case-tools.lookup_ticket`, `case-tools.write_note`, `case-tools.send_reply` | `balanced-reasoning` |
| `support.policy_lookup` | false | 0 | `case-tools.lookup_ticket` | `fast-extraction` |

`support.policy_lookup.allowed_tool_ids` must be a strict subset of the coordinator's remaining ceiling. An equal or wider ceiling returns `CEILING_EXCEEDED`.
`model_policy` is a capability class, not a vendor model id.

## 4. Fill-in template

| Principal | Type | Scope | Allowed tool ids | Approval | Notes |
|---|---|---|---|---|---|
| `usr_…` | user | `ws_…` | `server.tool` | `none` / `per_run` / `per_call` | |
| `svc_…` | service | integration | | | no user role implied |
| `job_…` | job | one workspace | | | idempotency key required |

## 5. Checks before you ship the matrix

- [ ] Every row resolves a role and a scope; no row says "all tools" or "inherit".
- [ ] `viewer` has no mutating tool, in discovery or in invocation.
- [ ] Every `external_side_effect` or `destructive` tool has an approval policy.
- [ ] Every child tool list is a strict subset of its parent's; every depth is bounded.
- [ ] Service and job principals are narrow, named, and cannot impersonate a user.
- [ ] The matrix names no credential, token, endpoint secret, or vendor model id.

Contract: [workspaces and access](../references/workspaces-and-access.md) §4 and
[MCP and tool policy](../references/mcp-and-policy.md) §5.
