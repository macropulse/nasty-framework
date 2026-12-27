# Storage and artifacts

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: artifact-envelope.v1, file-event.v1 · templates: —
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it.

**Use when:** designing file storage, metadata, artifact rendering, change events, snapshots,
backup recovery, or export for a workspace product.

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[runtime and delegation](runtime-and-delegation.md), [MCP and tool policy](mcp-and-policy.md).

**Example used throughout:** the synthetic customer-support workbench from
`workspaces-and-access.md`. Workspace `ws_cs_1042` holds case notes, a CSV export, and a chart.
All data is synthetic.

---

## 1. Sources of truth

Keep four stores distinct. Do not let one become an accidental authority for another.

| Store | Owns | Never owns |
|---|---|---|
| Byte store (filesystem or object store) | File bytes | ACLs, display names, artifact typing |
| Metadata store (database) | `file_id`, `path`, versions, hashes, `file_state`, artifact rows, grants, snapshots, event log | Conversation messages |
| Runtime store | Conversation history, run records, tool-call records | File bytes, membership |
| Identity store | Actor identity, private memory, preferences | Workspace files or membership |

Rules:

1. Bytes are the content source of truth. A database row may describe a file but must not be
   the only place its content exists.
2. Metadata is the authority for visibility, naming, versions, and provenance. A file present
   on disk without a committed metadata row is not visible to users.
3. An artifact is a typed descriptor. It is not a file and not executable code. It may point to
   a file version or carry bounded inline data.
4. A change event is a refresh signal, not a source of truth. Clients re-read metadata after an
   event; they never reconstruct state from events alone.
5. A backup on the same node or volume is not disaster recovery. Recovery requires an
   independent copy and a restore drill.

---

## 2. Stable identifiers

| Field | Meaning | Rule |
|---|---|---|
| `tenant_id`, `workspace_id` | Scope | Every row and every storage key is scoped by both |
| `file_id` | Stable file identity | `file_<opaque>`; unchanged by rename or move |
| `version_id` | One immutable content version | `ver_<opaque>`; never reused |
| `path` | Current workspace-relative path | POSIX, NFC-normalized, no leading slash |
| `content_hash` | Content digest | `sha256:<64 lowercase hex>` |
| `size_bytes` | Byte length of this version | Integer, non-negative |
| `mime_type` | Declared media type | Validated against a supported allow-list |
| `file_state` | Lifecycle state | `pending`, `committed`, `deleted`, `missing`, `quarantined` |
| `artifact_id` | Stable typed result | `art_<opaque>`; stable in live and replay |
| `artifact_type` | Renderer contract | `text`, `table`, `chart`, `file_link`, `proposal` |
| `artifact_status` | Result state | `draft`, `final`, `superseded`, `unavailable` |
| `schema_version` | Artifact payload version | Integer, monotonic per type |
| `event_id` | One change event | `evt_<opaque>`; unique forever |
| `snapshot_id` | One workspace snapshot | `snap_<opaque>` |
| `run_id`, `session_id` | Provenance | Copied from the trusted binding, never from tool input |
| `actor_id`, `binding_id` | Accountable writer | Copied from the verified binding that authorized the write; never from a client field |
| `as_of` | Data observation time | RFC 3339 UTC; distinct from `created_at` |
| `source` | Human-readable provenance label | Short, non-secret string |
| `created_at`, `updated_at` | Record timestamps | RFC 3339 UTC |
| `deleted_at`, `purge_after` | Tombstone window | RFC 3339 UTC |

Do not key user-visible references on `path` alone. A path can be renamed and can be reused
after deletion. Key persistent references on `file_id` plus `version_id`, and treat `path` as a
display hint that may be stale.

---

## 3. Path and key rules

A workspace-relative path must satisfy all of the following:

- non-empty, UTF-8, NFC-normalized, at most the configured length;
- uses `/` as the separator, with no leading `/`, no trailing `/`, no empty segment;
- contains no `.` or `..` segment, no NUL, no backslash, no control characters;
- does not begin with a reserved internal segment such as `.internal/` or `.meta/`;
- resolves inside the workspace root after a symlink-rejecting walk;
- has an extension in the workspace's allow-list for writable content.

Storage keys are derived, never accepted from a client:

```text
object_key = "workspaces/" + workspace_id + "/" + path
```

The metadata store stores the canonical `path` and the derived `object_key`. If the backend is
a local filesystem, the same rules apply to the resolved path. A write that escapes the
workspace root fails with `PATH_ESCAPE`, not with a best-effort clamp. A symlink encountered in
the path walk fails with `SYMLINK_REJECTED` and is quarantined; it is never followed.

Case sensitivity and Unicode normalization are deployment properties. Declare them in workspace
settings and apply them consistently on read, write, rename, and export. Two paths that differ
only by normalization must not create two visible files.

---

## 4. File identity and versions

- `file_id` is created on first successful upload and survives rename, move, and content
  replacement.
- Every committed version records the acting `actor_id` and the `binding_id` that authorized the
  write, next to the `run_id`, `session_id`, and `origin` that produced it. A client-supplied
  `actor_id` or `binding_id` is rejected with `BINDING_MISMATCH`; the stored values always come
  from the verified binding.
- Each successful write creates a new `version_id` with its own `content_hash` and `size_bytes`.
  Older versions remain addressable until retention allows pruning.
- `path` points at the current version. Renaming updates `path` in metadata; it does not create
  a new content version.
- A reference may use `file_id` + `version_id` (exact) or `file_id` alone (latest committed).
  A reference to `version_id` never silently resolves to a different version.
- If a stored display path no longer matches the file's current path, the reader resolves by
  `file_id` and either returns the current `path` or reports `PATH_STALE`. It does not create a
  duplicate file at the old path.

### Write protocol

A write is a two-phase operation. The order matters because a crash can happen at any point.

1. Authorize the binding, workspace, role, and path.
2. Check quota and extension before accepting bytes.
3. Reserve a metadata row: `file_id` (new or existing), new `version_id`, `file_state =
   pending`, `actor_id`, `binding_id`, `run_id`, `session_id`.
4. Write to a temporary object in the same directory or bucket prefix, opened with
   no-follow semantics. Never write directly over the live object.
5. Flush and fsync the temp object; verify `size_bytes` and `content_hash` while streaming or
   immediately after.
6. Atomically rename/replace the temp object into its final key.
7. Commit metadata: `file_state = committed`, `content_hash`, `size_bytes`, `updated_at`.
8. Append an `event_id` of type `file.added` or `file.changed`, then write the audit record
   with its own `audit_id`.
9. Return `file_id`, `version_id`, `path`, `content_hash`, `size_bytes`.

Conditional writes use `if_match_version_id`. If the current committed version differs, the
write fails with `VERSION_CONFLICT` and returns the current `version_id`; no temp object is
promoted and no partial content is visible.

### Crash recovery matrix

| Crash point | On-disk state | Metadata state | Recovery action |
|---|---|---|---|
| After 3 | No object | `pending` row | Delete or expire the pending row after a grace period |
| After 5, before 6 | Temp object only | `pending` row | Remove the temp object; no visible file |
| After 6, before 7 | Final object present | `pending` row | Hash the object; if it matches the pending row, commit; otherwise quarantine |
| After 7, before 8 | Final object present | `committed` row, no event | Emit a synthetic `file.reconciled` event with `origin = reconcile` |
| After 8 | Consistent | Consistent | Nothing |

Do not leave a visible file whose metadata says `pending`. Do not delete a committed object
merely because its event is missing.

---

## 5. Lifecycle and recovery

### States

| `file_state` | Visible to readers | Meaning |
|---|---|---|
| `pending` | No | Write in progress or crashed before commit |
| `committed` | Yes | Bytes and metadata agree |
| `deleted` | No | Tombstone; bytes may remain for a restore window |
| `missing` | No | Metadata says committed but bytes are absent; alert |
| `quarantined` | No | Unsafe content or a symlink/path violation; operator review |

Transitions are explicit and audited. A file cannot move from `deleted` back to `committed`
without creating a new `version_id`.

### Delete and restore

1. Authorize the delete.
2. Set `file_state = deleted`, `deleted_at`, and `purge_after` (workspace retention window).
3. Stop serving the file. Readers receive `FILE_NOT_FOUND`; an owner may receive
   `FILE_DELETED` with a restore option while the window is open.
4. Restore before `purge_after` creates a new `version_id` that references the prior
   `content_hash`; the `file_id` is unchanged. This is a restore, not a rewind of history.
5. Purge is irreversible, removes bytes, and is audited with the actor and reason.

### Reconciliation

Run reconciliation at startup and on demand; it must be safe to run while the service is live.

- **Metadata without bytes:** mark `file_state = missing`, alert, and make dependent artifacts
  `unavailable`. Do not render an empty file as if it were the real content.
- **Bytes without metadata:** quarantine the object and record `origin = reconcile`. An operator
  may adopt it with an explicit `file_id` and provenance; the system never silently adopts
  unknown bytes.
- **Hash mismatch:** quarantine and alert. Never overwrite the metadata hash to match a
  suspicious object.
- **Path mismatch:** resolve by `file_id`; if two committed rows claim the same canonical path,
  flag `METADATA_CONFLICT` and do not serve either until resolved.
- **Pending rows older than the grace period:** remove the row and any temp object.

Reconciliation emits bounded, idempotent events. Re-running it must not create duplicate
`file_id`s or duplicate visible files.

### Backup and restore

- Back up bytes and metadata as a matched pair, with a manifest of `file_id`, `version_id`,
  `path`, `content_hash`, and `size_bytes`.
- Restore to a clean target first. Verify every manifest hash and every ACL row before pointing
  traffic at it.
- Restoring over a live store requires an explicit conflict report; never merge two divergent
  metadata sets silently.
- Test restore on a schedule. A backup that has never been restored is an untested assumption.

---

## 6. Typed artifacts

An artifact is the stable, typed result of a run. The first slice is intentionally small:
`text`, `table`, `chart`, and `file_link`, plus `proposal` for approval cards.

### Envelope

| Field | Required | Meaning |
|---|---|---|
| `artifact_id` | yes | Stable identity, server-minted |
| `artifact_type` | yes | One of the supported types |
| `schema_version` | yes | Payload schema version |
| `title` | no | Display title |
| `source` | yes | What produced it, e.g. `case-triage-tool` |
| `as_of` | yes | Observation time of the underlying data |
| `content_hash` | yes for persisted artifacts | Hash of canonical payload bytes |
| `file_ref` | for file-backed artifacts | `{file_id, version_id, path}` |
| `created_at` | yes | Creation time |
| `artifact_status` | yes | `draft`, `final`, `superseded`, or `unavailable` |
| `supersedes_artifact_id` | no | Prior artifact replaced by this one |
| `run_id`, `session_id` | yes | Provenance from the binding |

Rules:

1. Artifacts are immutable once `final`. A revision is a new `artifact_id` with
   `supersedes_artifact_id`; never mutate a final artifact in place.
2. The agent references an artifact by exact `artifact_id` or by a workspace-relative file link.
   It does not invent a second identifier for the same result.
3. Deterministic tools compute; the agent narrates; the viewer renders. The agent must not
   redraw a chart or recompute a table from prose.
4. Artifact payloads are data. Never treat an artifact as trusted executable code, a shell
   script, or a template with side effects.
5. Unknown `artifact_type` or `schema_version` degrades to a text summary plus a download link.
   It never renders blank and never executes a fallback script.
6. If the backing file is `missing`, the artifact becomes `unavailable` with a reason. A stale
   cached body must not be presented as current.

### Deterministic tool output

A tool that produces a table or chart returns the full, bounded data needed to render it, plus
`source` and `as_of`. The renderer does not fetch a second, possibly different dataset. If the
tool omits rows or draws an incomplete series, it must say so in the artifact notes; silent
truncation is a failure.

---

## 7. Snapshot, rewind, and restore are different operations

| Operation | What it changes | What it must not do |
|---|---|---|
| Snapshot | Records a consistent manifest of file versions | Change any file |
| Restore snapshot | Creates new versions matching the manifest | Delete post-snapshot files without explicit instruction |
| Conversation rewind | Moves the visible conversation point | Revert files or external effects |
| Backup restore | Rebuilds a workspace on a clean target | Merge silently into a live store |

### Snapshot

A snapshot record contains `snapshot_id`, `workspace_id`, `created_at`, `reason`,
`snapshot_status` (`complete`, `partial`, `failed`), and a manifest of `path`, `file_id`,
`version_id`, `content_hash`, and `size_bytes`. Capture it after quiescing writes where possible;
if not possible, mark it `partial` and say which paths raced.

### Restore snapshot

Restoring is a new write wave. For each manifest entry whose current version differs, create a
new `version_id` with the snapshot's content. Files created after the snapshot remain unless the
operator explicitly chooses "remove additions". The audit record names the snapshot, the actor,
and every created or removed path.

### Conversation rewind

Rewinding a conversation does not undo file writes, tool side effects, sent messages, or
published artifacts. If a product offers rewind, the UI must show the files that changed since
the target point and require a separate decision. Never describe rewind as "undo everything".

---

## 8. Change events and live viewers

An event carries:

| Field | Meaning |
|---|---|
| `event_id` | Unique, stable event identity |
| `tenant_id`, `workspace_id` | Scope |
| `seq` | Monotonic per workspace |
| `event_type` | `file.added`, `file.changed`, `file.deleted`, `file.quarantined`, `file.reconciled` |
| `path`, `file_id`, `version_id` | What changed |
| `origin` | `tool`, `upload`, `native_write`, `reconcile`, or `blueprint` |
| `created_at` | Event time |

Rules:

- Debounce per path; coalesce rapid changes but never drop the final state.
- A subscriber treats the event as a hint and re-reads metadata. It does not trust the event
  payload as the complete file record.
- If a client misses events, it performs a full metadata resync from a cursor. A gap is
  reported as `SYNC_GAP`, not silently filled with guesses.
- Deleting a file emits a delete event; a later restore emits an add/change event with the new
  `version_id`. The UI must not resurrect a stale viewer tab without re-reading.
- Event delivery is at-least-once. Consumers dedupe on `event_id`.

---

## 9. Quotas and retention

- Enforce per-workspace `quota_bytes` and `quota_files` before accepting bytes, not after.
- A failed quota check returns `QUOTA_EXCEEDED` with current usage and the limit. It never
  evicts another file to make room.
- Count only `committed` versions toward content quota. Bound temp objects separately so a
  crash cannot consume the workspace quota indefinitely.
- Retention prunes old `version_id`s only when no artifact, snapshot, or publication references
  them. A prune that would break a reference must fail with `REFERENCE_IN_USE`.
- Deleting a workspace requires owner confirmation, an export, and a retention delay. Purge is
  audited and irreversible.

---

## 10. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| Path escapes workspace root | `PATH_ESCAPE` | Reject before write; audit |
| Symlink in path | `SYMLINK_REJECTED` | Reject; quarantine; audit |
| Reserved internal path | `PATH_RESERVED` | Reject |
| Extension not allowed | `EXTENSION_NOT_ALLOWED` | Reject before accepting bytes |
| File exceeds size limit | `FILE_TOO_LARGE` | Reject; no partial object |
| Quota exceeded | `QUOTA_EXCEEDED` | Reject; report usage; no eviction |
| Conditional write lost race | `VERSION_CONFLICT` | Reject; return current `version_id` |
| Metadata/bytes disagree | `FILE_STATE_CONFLICT` | Mark missing/quarantined; do not serve |
| Duplicate canonical path | `METADATA_CONFLICT` | Stop serving both; operator review |
| Artifact schema unknown | `ARTIFACT_SCHEMA_UNSUPPORTED` | Fallback text + download |
| Artifact backing file absent | `ARTIFACT_UNAVAILABLE` | Render unavailable with reason |
| Snapshot partial | `SNAPSHOT_PARTIAL` | Record `snapshot_status = partial`; list raced paths |
| Restore would break references | `REFERENCE_IN_USE` | Reject prune; keep referencing versions |
| Event cursor gap | `SYNC_GAP` | Full resync; do not guess |
| Stored display path no longer matches the current path | `PATH_STALE` | Resolve by `file_id` and return the current path; never create a duplicate at the old path |
| File is deleted and still inside the restore window | `FILE_DELETED` | Stop serving content; the owner may restore; readers see `FILE_NOT_FOUND` |

Every failure is explicit. A missing file is never rendered as an empty file; a failed write is
never reported as success; an unsupported artifact is never silently dropped.

---

## 11. Acceptance check

**Setup**

- Workspace `ws_cs_1042` with editor `usr_editor_bo`.
- Files: `notes/support-case.md`, `exports/tickets.csv`, `charts/volume.json`.
- A synthetic table artifact `art_tickets_01` backed by `exports/tickets.csv`.

**Checks**

1. Upload `notes/support-case.md`. Expect a `file_id`, `version_id`, `content_hash`, and
   `file_state = committed`. Read it back and compare the hash.
2. Rename it to `notes/support-case-intake.md`. Expect the same `file_id`, a new `path`, and an
   unchanged `version_id`. A stored reference to the old path resolves by `file_id` or reports
   `PATH_STALE`; it must not create a second file.
3. Perform two conditional writes with the same `if_match_version_id` concurrently. Expect one
   success and one `VERSION_CONFLICT` naming the winner's `version_id`; the loser must leave no
   partial bytes.
4. Simulate a crash after the temp object is written but before the rename. Restart and
   reconcile. Expect no visible file, the temp object removed, and the pending row resolved.
5. Simulate a crash after the rename but before metadata commit. Reconcile. Expect the object
   adopted only if its hash matches the pending row; otherwise `quarantined`.
6. Delete `notes/support-case-intake.md`. Expect `file_state = deleted`, readers get
   `FILE_NOT_FOUND`, and the owner can restore before `purge_after`. Restore and confirm a new
   `version_id` with the same `file_id` and `content_hash`.
7. Remove the backing file for `art_tickets_01` out of band, then reconcile. Expect
   `file_state = missing` and the artifact renders `unavailable` with a reason; it must not
   render an empty table.
8. Re-create `exports/tickets.csv` with its original fixture bytes and reconcile (check 7 removed
   the backing file). Create a snapshot, edit the CSV, then restore the snapshot. Expect a new,
   distinct `version_id` whose `content_hash` equals the snapshot entry's `content_hash`, the
   post-snapshot version still present, and an audit record naming the snapshot and actor.
9. Fetch `art_tickets_01` in live mode, reconnect, and fetch it again in replay. Expect the same
   `artifact_id`, `content_hash`, and `as_of`; no duplicate artifact and no re-execution.
10. Export the workspace. Expect relative paths, `file_id`/`version_id` metadata, no credentials,
    no private actor memory, and a manifest whose hashes match the exported bytes.
11. Restore a backup to a clean target. Expect every manifest hash and ACL row to verify before
    the target is marked ready. A same-node copy alone must not be accepted as disaster
    recovery.

**Pass criteria**

- Bytes and metadata agree after every crash point and after reconciliation.
- Renames never change `file_id`; versions are immutable.
- Failed writes are never visible; failed reads are explicit.
- Artifacts survive reconnect with stable identities and never execute code.
- Snapshot restore is additive and audited; rewind is not presented as a file undo.
- Export and restore preserve references without leaking secrets or private memory.
