# Runtime and delegation

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: templates/worker-manifest.coordinator.json, templates/worker-manifest.policy-lookup.json
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it.

**Use when:** designing the run/session model, reconnect and history reconstruction, worker
manifests, child runs, budgets, or cancellation.

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[storage and artifacts](storage-and-artifacts.md), [MCP and tool policy](mcp-and-policy.md).

**Example used throughout:** the synthetic customer-support workbench. Coordinator run
`run_case1042_01` handles an inbound ticket, delegates one bounded task to a policy-lookup
worker, and returns a draft reply with a table artifact. All data is synthetic.

---

## 1. Run contract

A run is one bounded execution of an agent. It is not a session, a message, a tool call, or a
browser tab.

| Field | Required | Meaning |
|---|---|---|
| `run_id` | yes | Stable run identity, `run_<opaque>` |
| `parent_run_id` | child only | Parent run that authorized this run |
| `root_run_id` | yes | Root of the delegation tree; equals `run_id` for a root run |
| `tenant_id`, `workspace_id` | yes | Scope, copied from the trusted binding |
| `actor_id` | yes | Accountable authenticated actor |
| `session_id` | yes | Conversation/session the run belongs to |
| `run_mode` | yes | `interactive`, `job`, or `delegated` |
| `worker_id` | yes | Role/manifest that defines this run's behavior |
| `retry_of_run_id` | no | Prior run this attempt retries, when applicable |
| `run_status` | yes | See state machine |
| `child_failures` | yes | Count of direct children that ended failed or timed out; default 0 |
| `budget` | yes | Limits granted at start |
| `usage` | yes | Consumed limits, updated at each step |
| `created_at`, `started_at`, `ended_at` | yes | RFC 3339 UTC |
| `cancel_requested_at` | no | Set when cancellation is requested |
| `error_code` | terminal only | Stable failure code |
| `partial` | yes | `true` when output is incomplete because of a budget, cancel, or child failure |

Rules:

- `run_id` is minted server-side and is stable across client disconnects, reloads, and replay.
  It is never derived from a message index, a browser tab, or a timestamp.
- A run belongs to exactly one workspace and one session. A run cannot be moved to another
  workspace; starting work elsewhere requires a new run with a new binding.
- Conversation history is owned by the runtime store. The UI projection is derived from history
  plus live events; it is not a second history.
- A run that has reached a terminal state never returns to `running`. A retry creates a new
  `run_id` with `retry_of_run_id` where the contract defines it.

---

## 2. Trusted binding for runs

Every run start and every resume carries a binding consistent with
`workspaces-and-access.md`:

- `binding_id`, `tenant_id`, `actor_id`, `workspace_id`, `session_id`, `run_id`;
- `role` and `capability_ceiling` at issue time;
- `run_mode` matches the run;
- `parent_run_id` for delegated runs;
- `issued_at`, `expires_at`, `binding_status`.

A run start without a binding fails with `BINDING_MISSING`. A resume whose `run_id` belongs to
another actor, workspace, or session fails with `RUN_SCOPE_MISMATCH`. The runtime must not
"resume the most recent run in this workspace" when the requested run is missing; it returns
`RUN_NOT_FOUND` and offers a history list that is itself authorized.

The working directory, a process environment variable, or a model-provided `run_id` is not a
binding. A client may ask to resume `run_abc`; it may not ask the server to guess which run it
meant.

---

## 3. Run state machine

| From | Event | To | Notes |
|---|---|---|---|
| — | admitted | `queued` | Binding and manifest validated |
| `queued` | worker starts | `running` | `started_at` set |
| `running` | needs approval | `waiting_approval` | Tool call suspended, not lost |
| `waiting_approval` | approved | `running` | Approval `approval_id` bound to same call and `arguments_hash` |
| `waiting_approval` | rejected/expired | `failed` | `APPROVAL_REJECTED` (approval owner: [MCP and tool policy](mcp-and-policy.md) §8) or `APPROVAL_EXPIRED` |
| `running` | normal end | `completed` | `ended_at`; partial may be false |
| `running` | unrecoverable error | `failed` | `error_code` set |
| `running` | budget exhausted | `failed` | `BUDGET_EXCEEDED`; partial may be true |
| `running` | cancel accepted | `cancelled` | After safe-point cleanup |
| `queued`/`running` | wall clock exceeded | `timed_out` | `TIMED_OUT`; partial may be true |

Terminal states: `completed`, `failed`, `cancelled`, `timed_out`. Terminal states are immutable.
Late tool results, late child results, or late approvals are recorded as ignored events with
`RUN_TERMINAL`; they never mutate a terminal run.

`waiting_approval` has its own deadline. An expired approval fails the suspended call, not the
whole run automatically; the run may continue if the manifest allows it. The run-level policy
must state which behavior applies.

---

## 4. Worker manifests

A worker manifest is the complete, reviewable declaration of a bounded role. It is versioned and
loaded by ID; prompts alone are not a manifest.

| Field | Meaning |
|---|---|
| `worker_id` | Stable role identity, e.g. `support.policy_lookup` |
| `manifest_version` | Integer; changes require review |
| `display_name` | Human label |
| `role` | Short responsibility statement |
| `allowed_tool_ids` | Exact allow-list, never a wildcard |
| `may_delegate` | Boolean; false for a leaf worker |
| `max_depth` | Maximum delegation depth below this worker |
| `input_schema` | JSON Schema for the delegated task |
| `result_schema` | JSON Schema for the worker's result |
| `budget_defaults` | Default limits, capped by the parent |
| `approval_policy` | Which effects require approval |
| `model_policy` | Provider-neutral capability class, not a vendor model ID |

Rules:

1. `allowed_tool_ids` is an explicit set. There is no "all tools", "all read tools", or
   "inherit the parent's tools" shorthand.
2. `may_delegate = false` means the worker cannot create children, even if the runtime supports
   it. A reviewer is non-delegating by default.
3. A manifest change is a new `manifest_version`, reviewed and audited. In-flight runs keep the
   version they started with; they do not hot-swap behavior mid-run.
4. The manifest is not a prompt. Instructions in a prompt cannot add a tool, raise a budget, or
   grant a workspace.
5. Workers are generic roles. Do not bake a domain persona, finance logic, or a specific
   vendor's model into the manifest.

### External runtime and provider-catalog binding

- Every worker or agent identifier dispatched to an external agent runtime must be explicitly declared in that runtime's configuration. Adapters must not assume an asynchronous prompt endpoint will return an HTTP error for an undeclared agent identifier; an async endpoint may accept the request (`204`) and silently drop execution.
- Operator-declared provider allow-lists and default model selections must take precedence over any external runtime's built-in default catalog so configured internal or gateway providers are selected deterministically.

---

## 5. Delegation

The coordinator delegates only when the task is separable, bounded, and useful in isolation.
Start with one child. Fan out only independent tasks that do not share mutable state.

### Admission checks

Before creating a child run, the runtime verifies all of the following. Any failure rejects the
delegation; it does not create a partial child.

1. The parent run exists and is `running` (or `waiting_approval` for a resumed call).
2. The parent's manifest has `may_delegate = true`.
3. The requested `worker_id` exists, is enabled for the tenant, and its `manifest_version` is
   allowed.
4. The child's workspace equals the parent's workspace; tenant and actor are unchanged.
5. The child's `capability_ceiling` is a **strict** subset of the parent's remaining ceiling:
   `child.allowed_tool_ids ⊂ parent.allowed_tool_ids`, with at least one tool removed. An equal
   set is not a strict subset for this check: a child asking for the parent's full ceiling is
   rejected with `CEILING_EXCEEDED` before dispatch, exactly like a wider set. "The parent's
   tools" is never an acceptable child ceiling.
6. The child's budget request does not exceed the parent's remaining budget.
7. `parent_depth + 1 <= max_depth` for the parent manifest and the tenant policy.
8. The delegated task validates against the worker's `input_schema`.
9. An idempotency key is present; a retry with the same key returns the existing child rather
   than creating a duplicate.

### Delegation record

| Field | Meaning |
|---|---|
| `run_id` | Child run |
| `parent_run_id` | Parent run |
| `root_run_id` | Root of the tree |
| `worker_id`, `manifest_version` | Child role |
| `delegated_by_actor_id` | Accountable actor (same as parent's) |
| `task_ref` | Bounded task input reference, not a free-form prompt dump |
| `budget` | Child limits |
| `created_at` | Creation time |
| `idempotency_key` | Retry key |

### Lineage and result handling

- A child result is returned to the parent as a bounded, schema-validated object. The parent
  verifies it before use; it does not blindly paste child prose into a user-facing answer.
- The parent may see the child's summary, tool trace, and artifact IDs. It does not receive the
  child's private reasoning or full internal prompt.
- A child failure does not erase the parent run. The parent records `child_failures` and may
  complete with `partial = true`, or fail if the manifest says the child is required.
- A child cannot grant itself more tools, a different workspace, or a larger budget. The
  admission check in §5 requires a strict subset, so an equal ceiling is rejected with
  `CEILING_EXCEEDED` just like a wider one.
- A child may not delegate to its own ancestor; that is `DELEGATION_CYCLE`.

---

## 6. Budgets

Budgets are explicit, reserved, and enforced at every step. They are not advisory.

| Field | Meaning |
|---|---|
| `max_wall_ms` | Wall-clock limit for the run |
| `max_turns` | Model/tool turns |
| `max_tool_calls` | Tool invocations, including retries |
| `max_child_runs` | Direct children |
| `max_cost_units` | Provider-neutral cost units |
| `max_output_bytes` | Bounded result size |

Rules:

1. The runtime reserves budget at dispatch and consumes it per turn, per tool call, and per
   child. It checks before starting the step, not after.
2. A child's budget is carved out of the parent's remaining budget. Unused child budget returns
   to the parent only when the child reaches a terminal state and the policy allows reclamation.
3. Exceeding a limit stops the step with `BUDGET_EXCEEDED`, records usage, and marks output
   `partial = true`. It never silently truncates and claims completion.
4. Wall-clock time includes waits for approval and child runs unless the manifest explicitly
   excludes them. Tool timeouts are separate and bounded.
5. Retries count toward `max_tool_calls`. A retry loop that consumes the budget fails closed.
6. Budgets are not a substitute for cancellation. A run can be cancelled before any limit is
   reached.

---

## 7. Cancellation and disconnect

These are different events and must stay different in the UI, the API, and the audit log.

| Event | Meaning | Effect |
|---|---|---|
| Disconnect | The client closed the view or lost the connection | Run continues; no cancel; reconnect resumes |
| Cancel request | An authorized actor asked to stop the run | `cancel_requested_at` set; cooperative stop |
| Timeout | A budget or deadline expired | `timed_out`; cleanup; partial output retained |
| Failure | An unrecoverable error | `failed`; error code recorded |

Cancellation rules:

1. `cancel(run_id, reason)` requires the same binding scope as the run (or an operator
   break-glass grant). It is idempotent.
2. The runtime sets `cancel_requested_at` and stops at the next safe point: before a new model
   turn, before a tool call, or after a tool returns. It does not kill a process mid-write if
   that would corrupt state.
3. Cancelling a parent requests cancellation of its children. A child's terminal state is
   `cancelled` with `CANCELLED_BY_PARENT`.
4. Cancelling a child does not automatically cancel the parent unless the parent manifest marks
   the child as required. The parent may continue and report the child as cancelled.
5. A late tool result after cancellation is recorded but not applied; the run stays `cancelled`.
6. Cancellation is not deletion. History, artifacts produced before the cancel, and audit rows
   remain available under normal authorization.
7. Closing a browser tab, navigating away, or losing the event stream never cancels a run. The
   UI must not send a cancel on unmount.

---

## 8. Reconnect and history reconstruction

The canonical history is the runtime's persisted record. Live events are a delivery mechanism
for the same facts, not a parallel history.

### Resume

1. The client presents `run_id`, `session_id`, and the last seen `event_id`/`seq`, plus a valid
   binding.
2. The server verifies scope and returns a bounded snapshot of the run: status, messages,
   tool-call summaries, child references, and artifact references.
3. If the cursor is still valid, the server replays events after it. If the gap is too large or
   the cursor is unknown, it returns `REPLAY_GAP` and the client rebuilds the projection from
   the snapshot. It does not guess missing events.
4. The client dedupes by `event_id` and orders by `seq`. Replayed events are marked
   `delivery_mode = replay`; this does not change their identity.

### Child cards

- Recover a child only through the trusted persisted `parent_run_id` relation.
- If the child is absent from a list response, do not conclude it never existed. Fetch by
  `run_id` and re-check scope.
- If it is still absent, render a `CHILD_NOT_FOUND` placeholder with the parent link. Do not
  silently drop the card, duplicate it, or substitute a similarly named child.
- Child cards use the child's own `run_id`, `worker_id`, `run_status`, tool-call IDs, and
  artifact IDs. The parent card never re-labels a child's result as its own.
- A child that is still running after a parent completes is shown as `orphaned` with a link to
  cancel or inspect it. It is not hidden.

### Stable identities

`run_id`, `parent_run_id`, `tool_call_id`, `artifact_id`, and `event_id` are identical in live
and replay. A reconnect must not mint a new `run_id` for the same execution, renumber tool
calls, or create a second artifact for the same result. The related `call_status` and
`artifact_status` values also match; only delivery metadata may differ.

---

## 9. Live/replay parity

Build one projection function and feed it from two sources: the live event stream and the
persisted history. Do not maintain separate rendering logic.

| Aspect | Live | Replay | Must match |
|---|---|---|---|
| `run_id`, `parent_run_id` | Yes | Yes | Exactly |
| `worker_id`, `run_status` | Yes | Yes | Exactly |
| `tool_call_id`, tool name, outcome | Yes | Yes | Exactly |
| `artifact_id`, `content_hash`, `as_of` | Yes | Yes | Exactly |
| Event order | `seq` | `seq` | Exactly |
| Display timestamps | Original | Original | Yes |
| Delivery metadata | `live` | `replay` | May differ; not identity |
| Tool side effects | Executed once | Not executed | Replay is read-only |

Rules:

- Replay never re-runs a tool. It renders persisted tool-call records and artifacts.
- Replay never re-sends an external message, re-publishes an artifact, or re-writes a file.
- A live-only event (for example, a transient token delta) may be omitted from replay if and
  only if the final message content and all stable IDs are preserved. Document the omission.
- If replay cannot reconstruct a stable ID, it shows the run as `incomplete_projection` with a
  reason. It does not invent an ID.

---

## 10. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| No binding on run start/resume | `BINDING_MISSING` | Reject; no run created |
| Binding tenant/workspace differs from run | `BINDING_MISMATCH` | Reject; audit |
| Run belongs to another actor/session/workspace | `RUN_SCOPE_MISMATCH` | Reject; do not reveal details |
| Run ID unknown in scope | `RUN_NOT_FOUND` | Reject; offer authorized history |
| Run already terminal | `RUN_TERMINAL` | Ignore mutation; return terminal record |
| Parent may not delegate | `DELEGATION_DENIED` | Reject; no child |
| Child ceiling is equal to or wider than the parent's remaining one | `CEILING_EXCEEDED` | Reject; no child |
| Delegation cycle | `DELEGATION_CYCLE` | Reject; audit |
| Delegation depth exceeded | `DEPTH_EXCEEDED` | Reject; no child |
| Child input invalid | `CHILD_INPUT_INVALID` | Reject; return schema errors |
| Child budget exceeds parent | `BUDGET_EXCEEDED` | Reject admission, not a partial child |
| Child result invalid | `CHILD_RESULT_INVALID` | Parent records failure; may continue |
| Child missing on reload | `CHILD_NOT_FOUND` | Render placeholder; do not drop |
| Budget limit hit | `BUDGET_EXCEEDED` | Stop; `partial = true`; record usage |
| Wall clock exceeded | `TIMED_OUT` | Stop; `partial = true` |
| Cancel requested | `CANCELLED` | Stop at safe point; idempotent |
| Child cancelled by an ancestor | `CANCELLED_BY_PARENT` | Child is terminal `cancelled`; the parent records the child instead of silently dropping it |
| Approval rejected by the approver | `APPROVAL_REJECTED` | Suspended call fails; run fails or continues per its manifest; `deny` audit row |
| Cancel of terminal run | `RUN_TERMINAL` | No-op, return terminal state |
| Event cursor gap | `REPLAY_GAP` | Rebuild from snapshot; no guessing |
| Projection cannot reconstruct | `INCOMPLETE_PROJECTION` | Show reason; no invented IDs |

All failures are visible to the caller with a stable code, and to the operator with a bounded,
redacted audit record. A child failure is not silently converted into a successful parent.

---

## 11. Acceptance check

**Setup**

- Workspace `ws_cs_1042`, session `sess_case1042`, actor `usr_editor_bo`.
- Root worker `support.coordinator` with `may_delegate = true`, `max_depth = 2`.
- Child worker `support.policy_lookup` with `may_delegate = false`, one read-only tool.
- A synthetic ticket and a policy table artifact.

**Checks**

1. Start a root run. Expect `run_id`, `root_run_id = run_id`, `run_status = running`, and a
   binding whose `workspace_id` matches the workspace.
2. Delegate one child. Expect a `run_id` for the child, `parent_run_id` equal to the root,
   `worker_id = support.policy_lookup`, and a child budget less than or equal to the parent's
   remaining budget.
3. Close the client connection without cancelling. Reconnect by `run_id` and `last_event_id`.
   Expect the same run, child, tool-call, and artifact IDs; no duplicate cards; no new run.
4. Replay the same run from `seq = 0`. Compare the projection with the live projection. Expect
   identical stable IDs, order, statuses, and artifact hashes; only `delivery_mode` differs.
5. Let the child exceed its `max_tool_calls`. Expect `BUDGET_EXCEEDED` on the child, child
   `run_status = failed`, parent still able to complete with `partial = true` and
   `child_failures = 1`.
6. Cancel the root while the child is running. Expect `cancel_requested_at` on both, child
   terminal `cancelled` with `CANCELLED_BY_PARENT`, root `cancelled` after cleanup, and no late
   tool result applied.
7. Send a late tool result after the root is terminal. Expect `RUN_TERMINAL` and no mutation.
8. Delegate a child with `workspace_id = ws_cs_1043` while the parent is in `ws_cs_1042`.
   Expect `BINDING_MISMATCH` and no child run created in either workspace.
9. Delegate with `allowed_tool_ids` containing a tool outside the parent's ceiling, or with the
   parent's full set (an equal ceiling). Expect `CEILING_EXCEEDED` and no child in both cases.
10. Attempt a third level of delegation when `max_depth = 2`. Expect `DEPTH_EXCEEDED`.
11. Reload a session whose child is missing from the list response but whose `parent_run_id`
    relation exists. Expect the server to fetch it by `run_id`; if still absent, render
    `CHILD_NOT_FOUND`, not a dropped or duplicated card.
12. Ask to resume a run belonging to `usr_owner_ana` using `usr_editor_bo`'s binding. Expect
    `RUN_SCOPE_MISMATCH`.
13. Inspect the audit trail. Expect one record per delegation admission/denial, cancellation,
    budget stop, and reconnect projection failure, with `run_id`, `parent_run_id`,
    `policy_decision`, and a reason code. No prompts, credentials, or full child reasoning.

**Pass criteria**

- Disconnect never cancels; cancel is idempotent and cascades per policy.
- Live and replay produce the same projection and stable IDs.
- A child cannot exceed the parent's workspace, actor, ceiling, depth, or budget.
- Child failure is contained; the parent does not silently claim success.
- Every failure is explicit, bounded, and auditable.
