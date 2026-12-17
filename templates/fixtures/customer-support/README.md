# Customer Support Case — synthetic fixtures

> The original v1.3.0 copies under `templates/case-workbench/` are kept byte-for-byte for compatibility with published fixture paths. Use this readable copy as the current reference and update its manifest when fixture bytes change.

One customer-support case, used by every reference. There is no real customer, account, ticket,
or message here, and nothing connects to a network service.

**Tenant:** `t_acme` · **Workspace:** `ws_cs_1042` ("Customer Support Case") · **Second workspace:**
`ws_cs_1043` (used only for cross-workspace denial checks)

| Fixture | Identity | Proves |
|---|---|---|
| [`binding.json`](binding.json) | `bnd_case01_root` | A synthetic trusted binding: issuer, validity window, mode, role, and a three-tool ceiling. It is not a credential and carries no signature bytes. |
| [`notes/support-case.md`](notes/support-case.md) | `file_case01_note` / `ver_case01_note_1` | A human-readable uploaded file with stable identity and a version |
| [`notes/support-case-reply.md`](notes/support-case-reply.md) | `file_case01_reply` / `ver_case01_reply_1` | A saved reply with a portable relative link to the CSV and recorded actor/binding provenance |
| [`exports/tickets.csv`](exports/tickets.csv) | `file_case01_csv` / `ver_case01_csv_1` | A table source whose bytes hash is checkable |
| [`artifacts/art_tickets_01.json`](artifacts/art_tickets_01.json) | `art_tickets_01` | A typed `table` artifact backed by the CSV, with `as_of` and payload hash |
| [`results/result_policy_lookup_01.json`](results/result_policy_lookup_01.json) | `result_policy_lookup_01` | The child's bounded result, valid against the leaf worker manifest's `result_schema` |
| [`denial-audit.json`](denial-audit.json) | `den_case01_read`, `den_case01_write` + two `aud_` rows | A cross-workspace read and a write-capable call, both denied with a null result, unchanged scoped state, and redacted audit rows |
| [`events/evt_case01_1.json`](events/evt_case01_1.json) | `evt_case01_1` / `seq 1` | The note upload event |
| [`events/evt_case01_2.json`](events/evt_case01_2.json) | `evt_case01_2` / `seq 2` | The CSV upload event |
| [`events/evt_case01_3.json`](events/evt_case01_3.json) | `evt_case01_3` / `seq 3` | The agent-written reply event (`origin = tool`) |
| [`fixture-manifest.json`](fixture-manifest.json) | — | Actor list, file hashes, sizes, states, per-write actor/binding provenance, and the backing-file relation |
| [`run-reference.json`](run-reference.json) | `run_case1042_01`, child `run_case1042_01_c1` | Live and replay projections with identical stable IDs |

## How the pieces relate

1. `notes/support-case.md` and `exports/tickets.csv` are uploaded into `ws_cs_1042` by
   `usr_editor_bo` under `bnd_case01_root`. Each upload mints a `file_id` and a first
   `version_id`; the manifest records the byte hash, size, acting actor, and binding.
2. `art_tickets_01` is a `table` artifact whose `file_ref` points at the CSV version. Its
   `content_hash` is the hash of its canonical payload, not of the CSV. If the CSV changes, the
   artifact does not silently update: a new artifact with `supersedes_artifact_id` is required.
3. `run_case1042_01` is the coordinator run. It delegates one bounded task to
   `run_case1042_01_c1` (`support.policy_lookup`), which calls `case-tools.lookup_ticket` once and
   returns `result_policy_lookup_01`, validated against the leaf worker's `result_schema`.
4. `run-reference.json` holds the same run, child, tool call, artifact, and event cursor in
   `live` and `replay`. Only `delivery_mode` differs.
5. `denial-audit.json` records step 9: a read and a write-capable call that name `ws_cs_1043`
   under the `ws_cs_1042` binding. Both are denied with `result = null`, both scoped state hashes
   are unchanged, and two redacted `deny` audit rows exist. It is a synthetic example, not a
   policy-engine log.
6. `ws_cs_1043` is never populated. It exists so a denial check has a real second workspace to
   name, not an invented one.

## Regenerating hashes

After editing a fixture byte file, recompute `fixture-manifest.json`, the artifact
`content_hash`, and the tool-call `arguments_hash` together. The checker fails on a stale hash
instead of letting the example drift. If a file's metadata projection changes, recompute the
`scoped_state` hashes in `denial-audit.json` the same way. Run both checks from the package root:

```bash
python3 scripts/check_package.py
python3 scripts/test_package.py
```

## What this fixture does not prove

It is not a server, a database, an MCP transport, or a browser. It proves that the documents,
schemas, identifiers, hashes, and the denial/audit evidence agree with each other. The offline
fixture tests in `scripts/test_package.py` replay the written rules against these files; that is a
deterministic restatement of the documents, not a policy engine. A live end-to-end claim needs a
real runtime, a real storage backend, and captured evidence; see
[acceptance](../../../references/acceptance.md) §9.
