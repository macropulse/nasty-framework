# Acceptance evidence sheet

Copy per run. Record only what you observed. A fixture pass is not a live end-to-end result, and
an unexercised capability is `untested`, not `pass`.

## 1. Package identity

| Field | Value |
|---|---|
| Package path | `productivity/nasty-framework/` |
| Package version | |
| Commit / working-tree state | |
| Checker command | `python3 scripts/check_package.py` |
| Checker result | |
| Date and operator | |

## 2. Environment

| Field | Value |
|---|---|
| Runtime adapter (if any) | |
| Storage backend (if any) | |
| Policy/registry service (if any) | |
| Browser and viewport (if any) | |
| Data class | synthetic only |

## 3. Fixture checks

| ID | Contract | Action | Expected | Observed | Evidence | Result |
|---|---|---|---|---|---|---|
| F1 | storage §4 | Upload `notes/support-case.md` | New `file_id` + `version_id`; hash matches bytes | | `fixture-manifest.json` | |
| F2 | storage §6 | Render `art_tickets_01` | Table from payload; no second fetch; no code executed | | `artifacts/art_tickets_01.json` | |
| F3 | storage §8 | Deliver `evt_case01_2` twice | Consumer re-reads metadata; dedupes on `event_id` | | `events/evt_case01_2.json` | |
| F4 | runtime §5 | Delegate to `support.policy_lookup` | Child ceiling is a strict subset; `parent_run_id` set; one child only | | `run-reference.json` | |
| F5 | runtime §9 | Compare live and replay | Same run, child, tool-call, artifact, cursor; `delivery_mode` differs | | `run-reference.json` | |
| F6 | access §3 | Read from `ws_cs_1043` with a `ws_cs_1042` binding | `BINDING_MISMATCH` or non-revealing denial; no bytes read | | | |
| F7 | mcp §2 | Discover as `usr_viewer_cy` | `lookup_ticket` only; mutating tools absent | | | |
| F8 | mcp §5 | Call `write_note` without approval | `APPROVAL_REQUIRED`; no mutation | | | |
| F9 | context §2 | Fetch another actor's pack | `MEMORY_SCOPE_MISMATCH`; no rows | | | |
| F10 | workbench §7 | Agent writes while the reader types | `highlight_only`; active element and tab unchanged | | | |
| F11 | access §3.1 | Load `binding.json` | Issuer, expiry, mode, role, and three-tool ceiling present; no signature bytes; matches the manifest | | `binding.json` | |
| F12 | runtime §5 | Validate the child result | `result_policy_lookup_01` validates against the leaf `result_schema` | | `results/result_policy_lookup_01.json` | |
| F13 | access §6 | Cross-workspace read under the `ws_cs_1042` binding | `BINDING_MISMATCH`; `result = null`; state hash unchanged; one redacted `deny` row | | `denial-audit.json` | |
| F14 | mcp §3 | Cross-workspace write-capable call | `BINDING_MISMATCH`; no mutation; one redacted `deny` row | | `denial-audit.json` | |

## 4. Negative checks

| Condition | Expected code | Observed | Evidence |
|---|---|---|---|
| No binding on a workspace call | `BINDING_MISSING` | | |
| Conditional write loses race | `VERSION_CONFLICT` | | |
| Hidden tool called directly | `TOOL_NOT_FOUND` | | |
| Child asks for a tool outside the parent ceiling | `CEILING_EXCEEDED` | | |
| Child asks for the parent's full (equal) ceiling | `CEILING_EXCEEDED` | | |
| Reference prose uses a failure code no table defines | checker negative test fails | | |
| Replay after a large cursor gap | `REPLAY_GAP` | | |
| Policy or registry unavailable | `POLICY_UNAVAILABLE` | | |

## 5. Boundary and gaps

- Fixture-only vs live runtime:
- Capabilities assumed but not exercised (event transport, approval UI, mobile sheet, second
  adapter):
- Known contradictions accepted for this run:
- Follow-up cards or issues:

## 6. Sign-off

| Check | Result |
|---|---|
| All relative links resolve | |
| JSON examples parse and match their schemas | |
| Fixture hashes and cross-document IDs reconcile | |
| Role/tool grants are respected; each child tool ceiling is a strict subset of its parent's remaining ceiling | |
| No credential, token, private key, or real personal data present | |
| Failures are explicit, and no failed write was reported as success | |
