#!/usr/bin/env python3
"""Local acceptance checker for the nasty-framework skill package.

Reads only this directory. No network, no provider, no runtime, no third-party packages.
Exit code 0 means every check passed.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from ast import Import, ImportFrom, parse, walk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASE = ROOT / "templates" / "fixtures/customer-support"
SCHEMA_DIR = ROOT / "templates" / "schema"

PASS: list[str] = []
FAIL: list[tuple[str, str]] = []
NOTES: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    if ok:
        PASS.append(f"PASS  {name}" + (f" — {detail}" if detail else ""))
    else:
        FAIL.append((name, detail))
    return ok


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def sha256_file(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return "sha256:" + hashlib.sha256(data).hexdigest(), len(data)


def canonical_hash(obj) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(raw.encode("utf-8")).hexdigest()


def markdown_files() -> list[Path]:
    return sorted([ROOT / "SKILL.md", *ROOT.glob("references/*.md"), *ROOT.glob("templates/**/*.md")])


# ---------------------------------------------------------------- frontmatter
def check_frontmatter() -> None:
    text = read(ROOT / "SKILL.md")
    if not text.startswith("---\n"):
        check("frontmatter present", False, "SKILL.md does not start with ---")
        return
    end = text.find("\n---", 4)
    if end == -1:
        check("frontmatter present", False, "closing --- not found")
        return
    block = text[4:end]
    fields = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip().strip('"').strip("'")
    check("frontmatter name", fields.get("name") == "nasty-framework",
          fields.get("name", "<missing>"))
    desc = fields.get("description", "")
    check("description <= 60 chars", 0 < len(desc) <= 60, f"{len(desc)} chars: {desc!r}")


# ---------------------------------------------------------------- links
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def check_links() -> None:
    broken = []
    total = 0
    for md in markdown_files():
        in_fence = False
        for lineno, line in enumerate(read(md).splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in LINK_RE.finditer(line):
                target = match.group(1)
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                total += 1
                clean = target.split("#", 1)[0]
                resolved = (md.parent / clean).resolve()
                if not resolved.exists():
                    broken.append(f"{md.relative_to(ROOT)}:{lineno} -> {target}")
    check("relative links resolve", not broken,
          f"{total} links checked" + (f"; broken: {broken}" if broken else ""))


# ---------------------------------------------------------------- JSON + schema
def json_type_ok(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def resolve_ref(root: dict, ref: str):
    if not ref.startswith("#/"):
        return None
    node = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def validate(instance, schema: dict, path: str = "$", root: dict | None = None) -> list[str]:
    errors: list[str] = []
    if root is None:
        root = schema
    if "$ref" in schema:
        target = resolve_ref(root, schema["$ref"])
        if target is None:
            return [f"{path}: unresolvable $ref {schema['$ref']!r}"]
        return validate(instance, target, path, root)
    expected = schema.get("type")
    if expected and not json_type_ok(instance, expected):
        return [f"{path}: expected {expected}, got {type(instance).__name__}"]
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} not in {schema['enum']}")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{path}: {instance!r} does not match {schema['pattern']}")
    if isinstance(instance, int) and not isinstance(instance, bool) and "minimum" in schema:
        if instance < schema["minimum"]:
            errors.append(f"{path}: {instance} < minimum {schema['minimum']}")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required {key!r}")
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                errors.extend(validate(value, props[key], f"{path}.{key}", root))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected property {key!r}")
    if isinstance(instance, list) and "items" in schema:
        for index, item in enumerate(instance):
            errors.extend(validate(item, schema["items"], f"{path}[{index}]", root))
    return errors


def load_all_json() -> dict[Path, object]:
    parsed = {}
    bad = []
    for path in sorted(ROOT.rglob("*.json")):
        try:
            parsed[path] = json.loads(read(path))
        except json.JSONDecodeError as exc:
            bad.append(f"{path.relative_to(ROOT)}: {exc}")
    check("JSON files parse", not bad, f"{len(parsed)} files" + (f"; {bad}" if bad else ""))
    return parsed


# ---------------------------------------------------------------- fixtures
STATE_FIELDS = ("path", "file_id", "version_id", "content_hash", "size_bytes", "file_state")


def workspace_state(manifest: dict, workspace_id: str) -> dict:
    """Canonical projection of committed file metadata for one workspace."""
    if workspace_id != manifest["workspace_id"]:
        rows: list[dict] = []
    else:
        rows = sorted(
            ({field: entry[field] for field in STATE_FIELDS} for entry in manifest["files"]),
            key=lambda row: row["path"],
        )
    return {
        "file_count": len(rows),
        "byte_total": sum(row["size_bytes"] for row in rows),
        "state_hash": canonical_hash(rows),
    }


def scoped_state(manifest: dict) -> dict:
    return {
        manifest["workspace_id"]: workspace_state(manifest, manifest["workspace_id"]),
        manifest["second_workspace_id"]: workspace_state(manifest, manifest["second_workspace_id"]),
    }


def check_fixtures(docs: dict[Path, object]) -> None:
    manifest_path = CASE / "fixture-manifest.json"
    manifest = docs.get(manifest_path)
    if not check("fixture manifest present", isinstance(manifest, dict)):
        return
    assert isinstance(manifest, dict)

    files = {entry["file_id"]: entry for entry in manifest["files"]}
    seen_paths = set()
    ok = True
    detail = []
    for entry in manifest["files"]:
        path = CASE / entry["path"]
        if not path.exists():
            ok = False
            detail.append(f"missing {entry['path']}")
            continue
        digest, size = sha256_file(path)
        if digest != entry["content_hash"]:
            ok = False
            detail.append(f"hash mismatch {entry['path']}")
        if size != entry["size_bytes"]:
            ok = False
            detail.append(f"size mismatch {entry['path']}")
        if entry["path"] in seen_paths:
            ok = False
            detail.append(f"duplicate path {entry['path']}")
        seen_paths.add(entry["path"])
    check("fixture byte hashes and sizes", ok, f"{len(files)} files" + (f"; {detail}" if detail else ""))

    ids_unique = len({e["file_id"] for e in manifest["files"]}) == len(manifest["files"]) and \
        len({e["version_id"] for e in manifest["files"]}) == len(manifest["files"])
    check("file and version ids unique", ids_unique, f"{len(manifest['files'])} entries")

    # actors and per-write provenance (C4)
    actors = {a["actor_id"]: a for a in manifest.get("actors", [])}
    actor_ok = (
        f"usr_editor_bo" in actors
        and actors["usr_editor_bo"]["role"] == "editor"
        and actors["usr_editor_bo"]["workspace_id"] == manifest["workspace_id"]
        and any(a["role"] == "owner" for a in actors.values())
        and any(a["workspace_id"] == manifest["second_workspace_id"] for a in actors.values())
        and len(actors) == len(manifest.get("actors", []))
    )
    check("manifest actor list", actor_ok, f"{len(actors)} actors")

    provenance = []
    for entry in manifest["files"]:
        actor = actors.get(entry.get("actor_id"))
        if not entry.get("binding_id"):
            provenance.append(f"{entry['file_id']} missing binding_id")
        if actor is None:
            provenance.append(f"{entry['file_id']} unknown actor_id")
        elif actor["workspace_id"] != manifest["workspace_id"]:
            provenance.append(f"{entry['file_id']} actor outside workspace")
        if entry.get("origin") not in {"tool", "upload", "native_write", "reconcile", "blueprint"}:
            provenance.append(f"{entry['file_id']} bad origin")
    check("file entries carry actor and binding provenance", not provenance,
          "; ".join(provenance) or f"{len(manifest['files'])} versions")

    artifact = docs.get(CASE / "artifacts" / "art_tickets_01.json")
    schema = docs.get(SCHEMA_DIR / "artifact-envelope.schema.json")
    if isinstance(artifact, dict) and isinstance(schema, dict):
        errors = validate(artifact, schema)
        check("artifact example validates", not errors, "; ".join(errors[:5]) or "schema v1")
        payload_hash = canonical_hash(artifact.get("payload", {}))
        check("artifact payload hash", artifact.get("content_hash") == payload_hash,
              payload_hash)
        ref = artifact.get("file_ref", {})
        backing = files.get(ref.get("file_id"))
        check("artifact backing reference", bool(backing)
              and backing.get("version_id") == ref.get("version_id")
              and backing.get("path") == ref.get("path"),
              f"{ref.get('file_id')} / {ref.get('version_id')}")
        entry = next((a for a in manifest["artifacts"] if a["artifact_id"] == artifact["artifact_id"]), None)
        check("artifact manifest row", bool(entry) and entry["content_hash"] == artifact["content_hash"]
              and entry["content_hash"] == payload_hash,
              artifact["artifact_id"])
    else:
        check("artifact example validates", False, "artifact or schema missing")

    csv_path = CASE / "exports" / "tickets.csv"
    if isinstance(artifact, dict) and csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        columns = {c["key"]: c["type"] for c in artifact["payload"]["columns"]}
        converted = []
        for row in rows:
            item = {}
            for key, value in row.items():
                item[key] = int(value) if columns.get(key) == "integer" else value
            converted.append(item)
        check("artifact rows equal CSV", artifact["payload"]["rows"] == converted,
              f"{len(rows)} of {len(rows)} rows")
        check("artifact notes claim no truncation",
              "no truncation" in artifact["payload"].get("notes", "").lower())

    # events
    event_schema = docs.get(SCHEMA_DIR / "file-event.schema.json")
    event_files = sorted((CASE / "events").glob("*.json"))
    events = [docs[p] for p in event_files]
    if isinstance(event_schema, dict):
        event_errors = []
        for path, event in zip(event_files, events):
            event_errors.extend(f"{path.name}: {e}" for e in validate(event, event_schema))
        check("event examples validate", not event_errors, "; ".join(event_errors[:5])
              or f"{len(events)} events")
    event_ids = {e["event_id"] for e in events}
    check("manifest event ids match fixture files", event_ids == set(manifest["event_ids"]),
          f"{len(event_ids)} ids")
    seqs = sorted(e["seq"] for e in events)
    check("event seq monotonic and unique", seqs == list(range(1, len(events) + 1)), str(seqs))
    mismatched = []
    for event in events:
        entry = next((f for f in manifest["files"] if f["path"] == event["path"]), None)
        if not entry or entry["file_id"] != event["file_id"] or entry["version_id"] != event["version_id"]:
            mismatched.append(event["event_id"])
    check("event file/version references", not mismatched,
          ", ".join(mismatched) if mismatched else f"{len(events)} events")
    scoped = all(e["tenant_id"] == manifest["tenant_id"] and e["workspace_id"] == manifest["workspace_id"]
                 for e in events)
    check("event tenant/workspace scope", scoped, manifest["workspace_id"])


# ---------------------------------------------------------------- binding (A2)
def check_binding(docs: dict[Path, object]) -> None:
    binding = docs.get(CASE / "binding.json")
    schema = docs.get(SCHEMA_DIR / "trusted-binding.schema.json")
    manifest = docs.get(CASE / "fixture-manifest.json") or {}
    run_ref = docs.get(CASE / "run-reference.json") or {}
    if not check("binding fixture present", isinstance(binding, dict) and isinstance(schema, dict),
                 "binding.json + trusted-binding.schema.json"):
        return
    assert isinstance(binding, dict) and isinstance(schema, dict)
    assert isinstance(manifest, dict) and isinstance(run_ref, dict)
    errors = validate(binding, schema)
    check("binding validates against schema", not errors, "; ".join(errors[:5]) or "schema v1")

    actors = {a["actor_id"]: a for a in manifest.get("actors", [])}
    actor = actors.get(binding.get("actor_id"), {})
    relationships = []
    if actor.get("role") != binding.get("role"):
        relationships.append("role differs from actor list")
    if actor.get("workspace_id") != binding.get("workspace_id"):
        relationships.append("workspace differs from actor list")
    if binding.get("workspace_id") != manifest.get("workspace_id"):
        relationships.append("workspace differs from manifest")
    if binding.get("tenant_id") != manifest.get("tenant_id"):
        relationships.append("tenant differs from manifest")
    if isinstance(run_ref, dict):
        if binding.get("run_id") != run_ref.get("live", {}).get("run", {}).get("run_id"):
            relationships.append("run_id differs from run reference")
        if binding.get("session_id") != run_ref.get("session_id"):
            relationships.append("session_id differs from run reference")
    if binding.get("binding_status") != "active":
        relationships.append("binding is not active")
    if str(binding.get("expires_at")) <= str(binding.get("issued_at")):
        relationships.append("expiry is not after issue time")
    if "not a credential" not in binding.get("fixture_note", ""):
        relationships.append("fixture_note does not mark the record as synthetic")
    if not re.fullmatch(r"[a-z0-9-]+", binding.get("signature_ref", "")):
        relationships.append("signature_ref carries unexpected material")
    check("binding cross-references resolve", not relationships, "; ".join(relationships) or "actor/run/manifest agree")

    coordinator = docs.get(ROOT / "templates" / "worker-manifest.coordinator.json")
    if isinstance(coordinator, dict):
        ceiling_ok = set(binding.get("capability_ceiling", [])) == set(coordinator.get("allowed_tool_ids", []))
        check("binding ceiling equals the coordinator ceiling", ceiling_ok,
              f"{sorted(binding.get('capability_ceiling', []))}")


# ---------------------------------------------------------------- workers
def ceiling_decision(child_tools, parent_tools) -> str | None:
    """Return None when the child ceiling is a strict subset, else CEILING_EXCEEDED."""
    child, parent = set(child_tools), set(parent_tools)
    if child < parent:
        return None
    return "CEILING_EXCEEDED"


def check_workers(docs: dict[Path, object]) -> None:
    parent = docs.get(ROOT / "templates" / "worker-manifest.coordinator.json")
    child = docs.get(ROOT / "templates" / "worker-manifest.policy-lookup.json")
    required = {
        "worker_id", "manifest_version", "display_name", "role", "allowed_tool_ids",
        "may_delegate", "max_depth", "input_schema", "result_schema", "budget_defaults",
        "approval_policy", "model_policy",
    }
    if not (isinstance(parent, dict) and isinstance(child, dict)):
        check("worker manifests present", False, "missing one or both manifests")
        return
    problems = []
    for name, manifest in (("coordinator", parent), ("policy-lookup", child)):
        missing = required - set(manifest)
        if missing:
            problems.append(f"{name} missing {sorted(missing)}")
        if manifest.get("allowed_tool_ids") and any(
                t in {"*", "all", "all_tools"} for t in manifest["allowed_tool_ids"]):
            problems.append(f"{name} uses a wildcard tool list")
        if any(not isinstance(v, int) for v in manifest["budget_defaults"].values()):
            problems.append(f"{name} has non-integer budget")
    check("worker manifest required fields", not problems, "; ".join(problems) or "both complete")

    decision = ceiling_decision(child["allowed_tool_ids"], parent["allowed_tool_ids"])
    check("child tool ceiling is a strict subset", decision is None,
          f"{sorted(child['allowed_tool_ids'])} ⊂ {sorted(parent['allowed_tool_ids'])}"
          + ("" if decision is None else f"; {decision}"))
    budget_ok = all(child["budget_defaults"].get(k, 0) <= parent["budget_defaults"].get(k, 0)
                    for k in child["budget_defaults"])
    check("child budget within parent", budget_ok, "all limits")
    depth_ok = child["max_depth"] <= parent["max_depth"] and (
        child["may_delegate"] or child["max_depth"] == 0)
    check("depth rule", depth_ok,
          f"child depth {child['max_depth']}, may_delegate {child['may_delegate']}")
    no_leaf_children = (not child["may_delegate"]) and child["budget_defaults"].get("max_child_runs", 0) == 0
    check("leaf cannot create children", no_leaf_children, "max_child_runs = 0")

    registry = read(ROOT / "references" / "mcp-and-policy.md")
    unknown = [tool for tool in parent["allowed_tool_ids"] if f"`{tool}`" not in registry]
    check("tool ids appear in the registry contract", not unknown, ", ".join(unknown) or "3 tools")
    vendor_free = all(re.fullmatch(r"[a-z][a-z0-9-]*", m["model_policy"]) for m in (parent, child))
    check("model policy is a capability class", vendor_free,
          f"{parent['model_policy']} / {child['model_policy']}")


# ---------------------------------------------------------------- child result (C5)
def check_child_result(docs: dict[Path, object]) -> None:
    result = docs.get(CASE / "results" / "result_policy_lookup_01.json")
    manifest = docs.get(ROOT / "templates" / "worker-manifest.policy-lookup.json") or {}
    run_ref = docs.get(CASE / "run-reference.json") or {}
    if not check("child result fixture present", isinstance(result, dict), "results/result_policy_lookup_01.json"):
        return
    assert isinstance(result, dict)
    if isinstance(manifest, dict):
        errors = validate(result, manifest.get("result_schema", {}))
        check("child result validates against the leaf result schema", not errors,
              "; ".join(errors[:5]) or "result_schema v2")
    if isinstance(run_ref, dict):
        refs = {call.get("result_ref") for call in run_ref.get("live", {}).get("tool_calls", [])}
        resolved = {p.stem for p in (CASE / "results").glob("*.json")}
        check("run result_ref resolves to the result fixture", bool(refs) and refs <= resolved,
              f"{sorted(refs)} vs {sorted(resolved)}")


# ---------------------------------------------------------------- denial evidence (A3)
BODY_SENTINEL = "two authorizations for the same amount"


def check_denial(docs: dict[Path, object]) -> None:
    denial = docs.get(CASE / "denial-audit.json")
    schema = docs.get(SCHEMA_DIR / "denial-evidence.schema.json")
    manifest = docs.get(CASE / "fixture-manifest.json") or {}
    binding = docs.get(CASE / "binding.json") or {}
    if not check("denial evidence present", isinstance(denial, dict) and isinstance(schema, dict),
                 "denial-audit.json + denial-evidence.schema.json"):
        return
    assert isinstance(denial, dict) and isinstance(schema, dict)
    assert isinstance(manifest, dict) and isinstance(binding, dict)
    errors = validate(denial, schema)
    check("denial evidence validates against schema", not errors, "; ".join(errors[:5]) or "schema v1")

    attempts = denial.get("attempts", [])
    operations = {a.get("operation") for a in attempts}
    check("denial covers a read and a write-capable call",
          operations == {"file_read", "tool_call"} and len(attempts) == 2,
          f"{sorted(operations)}")

    attempt_problems = []
    for attempt in attempts:
        if attempt.get("result") is not None or attempt.get("result_bytes") != 0:
            attempt_problems.append(f"{attempt.get('attempt_id')} returned data")
        if attempt.get("mutation_observed") is not False:
            attempt_problems.append(f"{attempt.get('attempt_id')} observed a mutation")
        if attempt.get("policy_decision") != "deny" or attempt.get("reason_code") != "BINDING_MISMATCH":
            attempt_problems.append(f"{attempt.get('attempt_id')} wrong decision")
        if attempt.get("target_workspace_id") != manifest.get("second_workspace_id"):
            attempt_problems.append(f"{attempt.get('attempt_id')} wrong target workspace")
        if binding and attempt.get("binding_id") != binding.get("binding_id"):
            attempt_problems.append(f"{attempt.get('attempt_id')} wrong binding")
    check("denial attempts return no result and no mutation", not attempt_problems,
          "; ".join(attempt_problems) or "2 attempts")

    write_attempt = next((a for a in attempts if a.get("operation") == "tool_call"), {})
    registry = read(ROOT / "references" / "mcp-and-policy.md")
    write_tool = write_attempt.get("requested", {}).get("tool_id", "")
    write_capable = bool(write_tool) and bool(
        re.search(r"`" + re.escape(write_tool) + r"`[^\n]*`effects = \[\"write\"\]`", registry)
    )
    check("denial write call names a write-capable registry tool", write_capable, write_tool or "<none>")

    computed = scoped_state(manifest)
    state = denial.get("scoped_state", {})
    check("denial scoped state matches the manifest projection",
          state.get("before") == computed and state.get("after") == computed,
          f"{computed[manifest['workspace_id']]['file_count']} files / "
          f"{computed[manifest['second_workspace_id']]['file_count']} in second workspace")
    check("denial leaves scoped state unchanged", state.get("before") == state.get("after"),
          "before == after")

    rows = denial.get("audit_rows", [])
    row_problems = []
    ids = [row.get("audit_id") for row in rows]
    if len(set(ids)) != len(ids):
        row_problems.append("duplicate audit ids")
    if len(rows) != len(attempts):
        row_problems.append("audit row count differs from attempt count")
    for row in rows:
        if row.get("policy_decision") != "deny" or row.get("reason_code") != "BINDING_MISMATCH":
            row_problems.append(f"{row.get('audit_id')} wrong decision")
        if row.get("tenant_id") != manifest.get("tenant_id"):
            row_problems.append(f"{row.get('audit_id')} wrong tenant")
        if binding and row.get("actor_id") != binding.get("actor_id"):
            row_problems.append(f"{row.get('audit_id')} wrong actor")
        if row.get("requested_workspace_id") != manifest.get("second_workspace_id"):
            row_problems.append(f"{row.get('audit_id')} wrong requested workspace")
        if not row.get("redacted_args"):
            row_problems.append(f"{row.get('audit_id')} has no redacted args")
        if len(row.get("result_summary", "")) > 200:
            row_problems.append(f"{row.get('audit_id')} result summary unbounded")
    check("denial audit rows are bounded and redacted", not row_problems,
          "; ".join(row_problems) or f"{len(rows)} rows")

    raw = read(CASE / "denial-audit.json")
    marker = "[REDACTED:body:"
    check("audit rows contain no note body", BODY_SENTINEL not in raw and marker in raw,
          "body replaced with a typed marker")


# ---------------------------------------------------------------- run reference (A1)
RUN_TREE = {
    "run": ("run_id", "root_run_id", "parent_run_id", "worker_id", "run_status", "partial",
            "child_run_ids"),
    "child_runs": ("run_id", "parent_run_id", "root_run_id", "worker_id", "run_status"),
    "tool_calls": ("tool_call_id", "run_id", "tool_id", "tool_version", "catalog_version",
                   "arguments_hash", "call_status"),
    "artifacts": ("artifact_id", "content_hash", "as_of", "artifact_status"),
    "cursor": ("last_seen_event_id", "last_seen_seq"),
}


def run_tree_projection(side: dict) -> dict:
    projection: dict = {}
    projection["run"] = {k: side.get("run", {}).get(k) for k in RUN_TREE["run"]}
    for list_key in ("child_runs", "tool_calls", "artifacts"):
        projection[list_key] = [
            {k: item.get(k) for k in RUN_TREE[list_key]} for item in side.get(list_key, [])
        ]
    projection["cursor"] = {k: side.get(k) for k in RUN_TREE["cursor"]}
    return projection


def check_run_reference(docs: dict[Path, object]) -> None:
    run_ref = docs.get(CASE / "run-reference.json")
    manifest = docs.get(CASE / "fixture-manifest.json")
    if not isinstance(run_ref, dict) or not isinstance(manifest, dict):
        check("run reference present", False, "missing run-reference.json")
        return
    live, replay = run_ref.get("live", {}), run_ref.get("replay", {})
    live_proj, replay_proj = run_tree_projection(live), run_tree_projection(replay)
    check("run-tree replay equality", live_proj == replay_proj,
          "run/child/tool/artifact/cursor identical"
          + ("" if live_proj == replay_proj else f"; replay differs: {replay_proj}"))
    declared = set(run_ref.get("stable_fields", []))
    checked_fields = set()
    for fields in RUN_TREE.values():
        checked_fields.update(fields)
    check("stable_fields equals the checked run-tree fields", declared == checked_fields,
          f"{len(declared)} fields")
    check("only delivery_mode differs", live.get("delivery_mode") == "live"
          and replay.get("delivery_mode") == "replay", "live / replay")

    calls = live.get("tool_calls", [])
    bad = [c["tool_call_id"] for c in calls if canonical_hash(c["arguments"]) != c["arguments_hash"]]
    check("tool-call arguments hash", not bad, ", ".join(bad) or f"{len(calls)} call")

    artifacts = live.get("artifacts", [])
    manifest_artifacts = {a["artifact_id"]: a for a in manifest["artifacts"]}
    artifact_ok = bool(artifacts) and all(
        a["artifact_id"] in manifest_artifacts
        and a["content_hash"] == manifest_artifacts[a["artifact_id"]]["content_hash"]
        for a in artifacts)
    check("run artifact identity matches manifest", artifact_ok,
          ", ".join(a["artifact_id"] for a in artifacts))

    child = (live.get("child_runs") or [{}])[0]
    child_ok = child.get("parent_run_id") == live["run"]["run_id"] and \
        child.get("root_run_id") == live["run"]["root_run_id"] and \
        child.get("worker_id") == "support.policy_lookup"
    check("child lineage", child_ok,
          f"{child.get('run_id')} -> {child.get('parent_run_id')}")
    check("run scope matches fixture", run_ref.get("workspace_id") == manifest["workspace_id"]
          and run_ref.get("tenant_id") == manifest["tenant_id"],
          f"{run_ref.get('tenant_id')} / {run_ref.get('workspace_id')}")


# ---------------------------------------------------------------- cross-doc
META_CODES = {"TOOL_NOT_ALLOWED"}  # named only as the code the contract refuses to use
CODE_TOKEN_RE = re.compile(r"`([A-Z][A-Z0-9_]{3,})`")


def failure_table_codes(text: str) -> set[str]:
    """Codes that appear in a reference's own worst-case table."""
    codes: set[str] = set()
    in_failure = False
    in_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("## "):
            in_failure = "failure behavior" in stripped.lower()
            continue
        if in_failure and stripped.startswith("|"):
            if re.fullmatch(r"\|[-| :]+\|", stripped):
                continue
            codes.update(CODE_TOKEN_RE.findall(stripped))
    return codes


def normative_texts() -> dict[str, str]:
    paths = [ROOT / "SKILL.md", *sorted(ROOT.glob("references/*.md"))]
    return {str(p.relative_to(ROOT)): read(p) for p in paths}


def defined_codes(texts: dict[str, str]) -> set[str]:
    defined: set[str] = set()
    for name, text in texts.items():
        if name.startswith("references/"):
            defined.update(failure_table_codes(text))
    return defined


def used_codes(texts: dict[str, str]) -> set[str]:
    used: set[str] = set()
    for text in texts.values():
        used.update(CODE_TOKEN_RE.findall(text))
    return used


def undefined_codes(texts: dict[str, str], meta_codes: set[str] | None = None) -> list[str]:
    exempt = META_CODES if meta_codes is None else meta_codes
    return sorted(used_codes(texts) - defined_codes(texts) - exempt)


def check_codes() -> None:
    texts = normative_texts()
    undefined = undefined_codes(texts)
    check("failure codes defined in a failure table", not undefined,
          f"{len(defined_codes(texts))} defined, {len(used_codes(texts) - META_CODES)} used"
          + (f"; undefined: {undefined}" if undefined else ""))


ID_RE = re.compile(
    r"\b(file|ver|art|evt|run|sess|bnd|call|ws|aud|den|result|usr)_[a-z0-9][a-z0-9_]*[a-z0-9]\b")


def fixture_identity_index(docs: dict[Path, object]) -> dict[str, str]:
    """Every identity must come from a fixture, not from a checker whitelist."""
    index: dict[str, str] = {}

    def add(value, source: str) -> None:
        if isinstance(value, str) and value:
            index.setdefault(value, source)

    manifest = docs.get(CASE / "fixture-manifest.json") or {}
    if isinstance(manifest, dict):
        add(manifest.get("workspace_id"), "manifest.workspace_id")
        add(manifest.get("second_workspace_id"), "manifest.second_workspace_id")
        for actor in manifest.get("actors", []):
            add(actor.get("actor_id"), "manifest.actors")
            add(actor.get("workspace_id"), "manifest.actors")
        for entry in manifest.get("files", []):
            add(entry.get("file_id"), "manifest.files")
            add(entry.get("version_id"), "manifest.files")
            add(entry.get("binding_id"), "manifest.files")
        for entry in manifest.get("artifacts", []):
            add(entry.get("artifact_id"), "manifest.artifacts")
        for event_id in manifest.get("event_ids", []):
            add(event_id, "manifest.event_ids")

    binding = docs.get(CASE / "binding.json") or {}
    if isinstance(binding, dict):
        for key in ("binding_id", "actor_id", "workspace_id", "session_id", "run_id"):
            add(binding.get(key), "binding.json")

    run_ref = docs.get(CASE / "run-reference.json") or {}
    if isinstance(run_ref, dict):
        add(run_ref.get("session_id"), "run-reference.json")
        add(run_ref.get("workspace_id"), "run-reference.json")
        live = run_ref.get("live", {})
        add(live.get("run", {}).get("run_id"), "run-reference.json")
        add(live.get("run", {}).get("root_run_id"), "run-reference.json")
        for child in live.get("child_runs", []):
            add(child.get("run_id"), "run-reference.json")
        for call in live.get("tool_calls", []):
            add(call.get("tool_call_id"), "run-reference.json")
            add(call.get("result_ref"), "run-reference.json")
        for artifact in live.get("artifacts", []):
            add(artifact.get("artifact_id"), "run-reference.json")
        add(live.get("last_seen_event_id"), "run-reference.json")

    for path in sorted((CASE / "results").glob("*.json")):
        add(path.stem, "results/")

    denial = docs.get(CASE / "denial-audit.json") or {}
    if isinstance(denial, dict):
        for attempt in denial.get("attempts", []):
            add(attempt.get("attempt_id"), "denial-audit.json")
            add(attempt.get("target_workspace_id"), "denial-audit.json")
            add(attempt.get("binding_id"), "denial-audit.json")
        for row in denial.get("audit_rows", []):
            add(row.get("audit_id"), "denial-audit.json")
            add(row.get("tool_call_id"), "denial-audit.json")
            add(row.get("requested_workspace_id"), "denial-audit.json")
            add(row.get("workspace_id"), "denial-audit.json")
    return index


def check_identifiers(docs: dict[Path, object]) -> None:
    known = fixture_identity_index(docs)
    seen = {}
    for path in markdown_files():
        for lineno, line in enumerate(read(path).splitlines(), 1):
            for match in ID_RE.finditer(line):
                token = match.group(0)
                if not re.search(r"\d", token):
                    continue  # field names such as file_id or run_id, not identities
                seen.setdefault(token, f"{path.relative_to(ROOT)}:{lineno}")
    unknown = sorted(token for token in seen if token not in known)
    check("synthetic identifiers resolve through fixtures", not unknown,
          f"{len(seen)} tokens from {len(known)} fixture identities"
          + (f"; unknown: {unknown[:8]}" if unknown else ""))


def check_slice_identities(docs: dict[Path, object]) -> None:
    """Every identity named in the vertical-slice steps resolves through a shipped fixture."""
    known = fixture_identity_index(docs)
    text = read(ROOT / "references" / "acceptance.md")
    start = text.find("## 6. Vertical slice")
    end = text.find("**Pass criteria**", start)
    unknown = []
    tokens = set()
    for line in text[start:end].splitlines():
        if not line.strip().startswith("|"):
            continue
        for match in ID_RE.finditer(line):
            token = match.group(0)
            if not re.search(r"\d", token):
                continue
            tokens.add(token)
            if token not in known:
                unknown.append(token)
    check("vertical-slice identities resolve through fixtures", not unknown,
          f"{len(tokens)} step tokens" + (f"; unresolved: {sorted(set(unknown))}" if unknown else ""))


FORBIDDEN = re.compile(
    r"(?i)\b(foxly|opencode|hermes|glass circuit|fsa_docs|workspace_doc_|openai|anthropic|"
    r"claude|gpt-4|deepseek|nvda|aurelia)\b")
SECRET_SHAPES = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
]


def check_text_hygiene() -> None:
    offenders, secrets = [], []
    for path in [*ROOT.rglob("*.md"), *ROOT.rglob("*.json"), *ROOT.rglob("*.csv")]:
        text = read(path)
        # README.md is the repository landing page and may showcase real
        # products built on the framework; the portable skill, references, and
        # templates remain strictly vendor/product-neutral.
        if path != ROOT / "README.md":
            for match in FORBIDDEN.finditer(text):
                offenders.append(f"{path.relative_to(ROOT)}: {match.group(0)}")
        for pattern in SECRET_SHAPES:
            if pattern.search(text):
                secrets.append(f"{path.relative_to(ROOT)}: {pattern.pattern[:24]}")
    check("no source/vendor/harness terms", not offenders, "; ".join(sorted(set(offenders))[:6]))
    check("no credential-shaped strings", not secrets, "; ".join(secrets[:6]))
    source = read(Path(__file__))
    imported = set()
    for node in walk(parse(source)):
        if isinstance(node, Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    check("checker is network-free", not ({"urllib", "requests", "httpx", "socket"} & imported),
          f"imports: {sorted(imported)}")


def check_tables() -> None:
    bad = []
    for md in markdown_files():
        block: list[tuple[int, str]] = []
        in_fence = False
        for lineno, line in enumerate(read(md).splitlines() + [""], 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            is_row = (not in_fence) and line.strip().startswith("|")
            if is_row:
                block.append((lineno, line))
            elif block:
                counts = {row.count("|") for _, row in block}
                if len(counts) > 1:
                    bad.append(f"{md.relative_to(ROOT)}:{block[0][0]} ({sorted(counts)})")
                block = []
    check("Markdown tables well-formed", not bad, "; ".join(bad[:5]))


# ---------------------------------------------------------------- modularization
BEGIN = "<!-- nasty-artefacts begin (generated; do not edit) -->"
END = "<!-- nasty-artefacts end -->"


def _header_line(entry) -> str:
    contracts = ", ".join(entry.get("contracts") or []) or "—"
    templates = ", ".join(entry.get("templates") or []) or "—"
    return f"> **Artefacts:** contracts: {contracts} · templates: {templates}"


def check_modularization() -> None:
    data = json.loads(read(ROOT / "contracts.json"))
    art = data.get("capability_artifacts", {})
    caps = set(data["capabilities"])
    check("capability_artifacts covers every capability", set(art) == caps,
          f"missing: {sorted(caps - set(art))} extra: {sorted(set(art) - caps)}")

    # Reference headers exist and are in sync with the manifest (drift = fail).
    drift, missing = [], []
    for cap, entry in sorted(art.items()):
        ref = ROOT / entry["reference"]
        if not ref.exists():
            missing.append(entry["reference"])
            continue
        text = read(ref)
        if BEGIN not in text or END not in text:
            missing.append(entry["reference"])
            continue
        block = text.split(BEGIN, 1)[1].split(END, 1)[0].strip()
        if block != _header_line(entry):
            drift.append(entry["reference"])
    check("reference artefact headers in sync", not drift and not missing,
          f"drift: {drift} missing: {missing}")

    # Orphan check: every template file must be claimed by a contract, a
    # capability's templates, or a shared artifact (file or directory prefix).
    covered: set[str] = set()
    for entry in data["contracts"].values():
        covered.add(entry["schema"])
        covered.update(entry["fixtures"])
    for entry in art.values():
        covered.update(entry["templates"])
    shared = data.get("shared_artifacts", [])

    def is_covered(rel: str) -> bool:
        if rel in covered:
            return True
        for s in shared:
            if rel == s or rel.startswith(s.rstrip("/") + "/"):
                return True
        return False

    orphans = []
    for path in sorted((ROOT / "templates").rglob("*")):
        if path.is_file():
            rel = str(path.relative_to(ROOT))
            if not is_covered(rel):
                orphans.append(rel)
    check("no orphan template files", not orphans, "; ".join(orphans[:8]))

    # Back-links: a schema declaring x-capability must name a real capability
    # and that capability must list the schema's contract.
    schema_to_contract = {e["schema"]: cid for cid, e in data["contracts"].items()}
    bad_links = []
    for schema in sorted(SCHEMA_DIR.glob("*.json")):
        obj = json.loads(read(schema))
        cap = obj.get("x-capability")
        if cap is None:
            continue
        rel = str(schema.relative_to(ROOT))
        cid = schema_to_contract.get(rel)
        entry = art.get(cap)
        ok = entry is not None and cid is not None and cid in (entry.get("contracts") or [])
        if not ok:
            bad_links.append(rel)
    check("schema back-links resolve", not bad_links, "; ".join(bad_links))


# ---------------------------------------------------------------- main
def main() -> int:
    print("nasty-framework package check")
    print(f"root: {ROOT}")
    print()

    check_frontmatter()
    check_links()
    docs = load_all_json()
    check_fixtures(docs)
    check_binding(docs)
    check_workers(docs)
    check_child_result(docs)
    check_denial(docs)
    check_run_reference(docs)
    check_codes()
    check_identifiers(docs)
    check_slice_identities(docs)
    check_text_hygiene()
    check_tables()
    check_modularization()

    for line in PASS:
        print(line)
    if FAIL:
        print()
        for name, detail in FAIL:
            print(f"FAIL  {name}")
            if detail:
                print(f"      {detail}")
    print()
    print(f"{len(PASS)}/{len(PASS) + len(FAIL)} checks passed")
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
