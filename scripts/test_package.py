#!/usr/bin/env python3
"""Deterministic offline tests for the nasty-framework fixture package.

Two kinds of test run here:

1. **Negative mutation tests** — take a shipped fixture, break one rule, and prove the checker's
   rule (or the recorded evidence) catches it. A test that passes only on the happy path proves
   nothing.
2. **Reference-model tests** — a ~40-line restatement of the written rules (binding validity, tab
   revalidation, ceiling admission) evaluated against the fixtures. This is a deterministic
   restatement of the documents, **not** a policy engine, and it is **not** evidence about any
   runtime, browser, or MCP transport.

Stdlib only, no network, no runtime. Exit code 0 means every test passed.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_package as cp  # noqa: E402

CASE = cp.CASE
RESULTS: list[tuple[str, bool, str]] = []


def test(name: str, fn) -> None:
    try:
        detail = fn()
        RESULTS.append((name, True, detail or ""))
    except AssertionError as exc:
        RESULTS.append((name, False, str(exc) or "assertion failed"))
    except Exception as exc:  # noqa: BLE001 - a crash is a failed test, not a skipped one
        RESULTS.append((name, False, f"{type(exc).__name__}: {exc}"))


def load(rel: str) -> dict:
    return json.loads((cp.ROOT / rel).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- (B1) code scan
def test_undefined_code_is_caught() -> str:
    texts = {
        "SKILL.md": "Use `BINDING_MISSING` and `TOTALLY_UNDEFINED_CODE` verbatim.",
        "references/example.md": "## 9. Failure behavior\n\n| Condition | Code | Effect |\n|---|---|---|\n"
                                 "| No binding | `BINDING_MISSING` | Reject |\n",
    }
    assert cp.undefined_codes(texts) == ["TOTALLY_UNDEFINED_CODE"], cp.undefined_codes(texts)
    clean = {
        "SKILL.md": "Use `BINDING_MISSING`.",
        "references/example.md": texts["references/example.md"],
    }
    assert cp.undefined_codes(clean) == [], cp.undefined_codes(clean)
    # The shipped package must be clean under the same scan.
    assert cp.undefined_codes(cp.normative_texts()) == [], cp.undefined_codes(cp.normative_texts())
    return "undefined code rejected; shipped package clean"


# ---------------------------------------------------------------- (B2) ceiling
def test_child_ceiling_equality_rejected() -> str:
    assert cp.ceiling_decision(["tool.a"], ["tool.a", "tool.b"]) is None
    assert cp.ceiling_decision(["tool.a", "tool.b"], ["tool.a", "tool.b"]) == "CEILING_EXCEEDED"
    assert cp.ceiling_decision(["tool.a", "tool.c"], ["tool.a", "tool.b"]) == "CEILING_EXCEEDED"
    assert cp.ceiling_decision([], ["tool.a"]) is None
    parent = load("templates/worker-manifest.coordinator.json")
    child = load("templates/worker-manifest.policy-lookup.json")
    assert cp.ceiling_decision(child["allowed_tool_ids"], parent["allowed_tool_ids"]) is None
    equal = {"allowed_tool_ids": list(parent["allowed_tool_ids"])}
    assert cp.ceiling_decision(equal["allowed_tool_ids"], parent["allowed_tool_ids"]) == "CEILING_EXCEEDED"
    return "strict subset admitted; equal and wider rejected"


# ---------------------------------------------------------------- (A1) replay
def test_run_tree_drift_is_caught() -> str:
    ref = load("templates/fixtures/customer-support/run-reference.json")
    live = cp.run_tree_projection(ref["live"])
    replay = cp.run_tree_projection(ref["replay"])
    assert live == replay, "shipped live and replay projections differ"

    drift = json.loads(json.dumps(ref))
    drift["replay"]["child_runs"][0]["run_status"] = "failed"
    assert cp.run_tree_projection(drift["live"]) != cp.run_tree_projection(drift["replay"]), \
        "a changed child status was not detected"

    drift = json.loads(json.dumps(ref))
    drift["replay"]["tool_calls"][0]["arguments_hash"] = "sha256:" + "0" * 64
    assert cp.run_tree_projection(drift["live"]) != cp.run_tree_projection(drift["replay"]), \
        "a changed arguments_hash was not detected"

    declared = set(ref["stable_fields"])
    checked = set()
    for fields in cp.RUN_TREE.values():
        checked.update(fields)
    assert declared == checked, f"stable_fields drift: {declared ^ checked}"
    return "run/child/tool/artifact/cursor drift detected; stable_fields complete"


# ---------------------------------------------------------------- (A1/C5) resolution
def test_step_identities_resolve_only_through_fixtures() -> str:
    docs = cp.load_all_json()
    index = cp.fixture_identity_index(docs)
    for required in ("bnd_case01_root", "usr_editor_bo", "file_case01_note", "ver_case01_note_1",
                     "file_case01_csv", "ver_case01_csv_1", "file_case01_reply",
                     "ver_case01_reply_1", "evt_case01_1", "evt_case01_2", "evt_case01_3",
                     "result_policy_lookup_01", "den_case01_read", "den_case01_write",
                     "aud_case01_deny_read", "aud_case01_deny_write"):
        assert required in index, f"{required} resolves nowhere"
    assert "file_case99_missing" not in index
    return f"{len(index)} fixture identities resolve"


# ---------------------------------------------------------------- (A2) binding
def test_binding_validity_model() -> str:
    binding = load("templates/fixtures/customer-support/binding.json")

    def decision(bind: dict, now: str, requested_workspace: str | None = None) -> str | None:
        """Reference restatement of workspaces-and-access §3.1 checks."""
        if bind.get("binding_status") != "active":
            return "BINDING_REVOKED"
        if now > bind["expires_at"]:
            return "BINDING_EXPIRED"
        if requested_workspace and requested_workspace != bind["workspace_id"]:
            return "BINDING_MISMATCH"
        return None

    assert decision(binding, "2026-12-07T08:00:00Z") is None
    assert decision(binding, "2026-12-07T08:00:00Z", "ws_cs_1042") is None
    assert decision(binding, "2026-12-07T08:00:00Z", "ws_cs_1043") == "BINDING_MISMATCH"
    assert decision(binding, binding["expires_at"]) is None
    assert decision(binding, "2026-12-07T10:00:00Z") == "BINDING_EXPIRED"
    revoked = dict(binding, binding_status="revoked")
    assert decision(revoked, "2026-12-07T08:00:00Z") == "BINDING_REVOKED"
    assert binding["run_mode"] == "interactive" and binding["role"] == "editor"
    assert len(binding["capability_ceiling"]) == 3
    assert "not a credential" in binding["fixture_note"]
    return "valid, mismatched, expired, revoked decisions differ"


# ---------------------------------------------------------------- (A3) denial
def test_denial_evidence_is_not_vacuous() -> str:
    manifest = load("templates/fixtures/customer-support/fixture-manifest.json")
    denial = load("templates/fixtures/customer-support/denial-audit.json")
    computed = cp.scoped_state(manifest)
    assert denial["scoped_state"]["before"] == computed
    assert denial["scoped_state"]["after"] == computed
    assert denial["scoped_state"]["before"] == denial["scoped_state"]["after"]

    for attempt in denial["attempts"]:
        assert attempt["result"] is None and attempt["result_bytes"] == 0
        assert attempt["mutation_observed"] is False
        assert attempt["policy_decision"] == "deny"

    # A byte change in the workspace projection must change the hash: the check is real.
    mutated = json.loads(json.dumps(manifest))
    mutated["files"][0]["size_bytes"] += 1
    assert cp.scoped_state(mutated) != computed, "scoped state hash ignored a byte change"

    write_row = next(r for r in denial["audit_rows"] if "tool_id" in r)
    body = write_row["redacted_args"]["body"]
    assert re.fullmatch(r"\[REDACTED:body:\d+\]", body), body
    raw = (CASE / "denial-audit.json").read_text(encoding="utf-8")
    assert cp.BODY_SENTINEL not in raw.lower()
    assert len(denial["audit_rows"]) == len(denial["attempts"]) == 2
    return "null results, unchanged state, typed redaction; byte change detected"


# ---------------------------------------------------------------- (C5) result
def test_child_result_schema_negative() -> str:
    manifest = load("templates/worker-manifest.policy-lookup.json")
    schema = manifest["result_schema"]
    result = load("templates/fixtures/customer-support/results/result_policy_lookup_01.json")
    assert cp.validate(result, schema) == []

    missing = {k: v for k, v in result.items() if k != "refund_window_days"}
    assert cp.validate(missing, schema), "missing required field was accepted"

    extra = dict(result, unreviewed_field=True)
    assert cp.validate(extra, schema), "unexpected property was accepted"

    wrong_type = dict(result, refund_window_days="30")
    assert cp.validate(wrong_type, schema), "string accepted where integer is required"

    ref = load("templates/fixtures/customer-support/run-reference.json")
    assert ref["live"]["tool_calls"][0]["result_ref"] == "result_policy_lookup_01"
    return "result validates; three negative mutations rejected"


# ---------------------------------------------------------------- (B3) tab rule
def test_tab_rename_does_not_inherit_a_draft() -> str:
    def tab_outcome(tab_file_id: str, event_file_id: str, same_path: bool) -> dict:
        """Reference restatement of workbench-ux §3 rule 1, §5, §8."""
        if tab_file_id == event_file_id:
            return {"action": "refresh" if same_path else "repoint", "preserve_draft": True}
        return {"action": "revalidate", "preserve_draft": False}

    repointed = tab_outcome("file_case01_note", "file_case01_note", same_path=False)
    assert repointed["action"] == "repoint" and repointed["preserve_draft"] is True

    revalidated = tab_outcome("file_case01_note", "file_case01_csv", same_path=True)
    assert revalidated["action"] == "revalidate" and revalidated["preserve_draft"] is False
    assert revalidated["preserve_draft"] is False  # the draft is never inherited

    untouched = tab_outcome("file_case01_note", "file_case01_note", same_path=True)
    assert untouched["preserve_draft"] is True
    return "same file_id keeps the draft; different file_id revalidates"


# ---------------------------------------------------------------- (C4) provenance
def test_file_provenance_matches_the_binding() -> str:
    manifest = load("templates/fixtures/customer-support/fixture-manifest.json")
    binding = load("templates/fixtures/customer-support/binding.json")
    actors = {a["actor_id"]: a for a in manifest["actors"]}
    for entry in manifest["files"]:
        assert entry["binding_id"] == binding["binding_id"], entry["file_id"]
        assert entry["actor_id"] == binding["actor_id"], entry["file_id"]
        assert actors[entry["actor_id"]]["workspace_id"] == manifest["workspace_id"]
    assert all("origin" in entry for entry in manifest["files"])
    return f"{len(manifest['files'])} versions carry actor and binding"


# ---------------------------------------------------------------- (B4/C1) docs
def test_doc_contracts_agree() -> str:
    event_schema = load("templates/schema/file-event.schema.json")
    storage = (cp.ROOT / "references/storage-and-artifacts.md").read_text(encoding="utf-8")
    for origin in event_schema["properties"]["origin"]["enum"]:
        assert f"`{origin}`" in storage, f"origin {origin} missing from storage §8"
    context = (cp.ROOT / "references/context-and-extensions.md").read_text(encoding="utf-8")
    access = (cp.ROOT / "references/workspaces-and-access.md").read_text(encoding="utf-8")
    assert "fail-open for optional guidance only" in context
    assert "one fail-open exception" in access.lower()
    runtime = (cp.ROOT / "references/runtime-and-delegation.md").read_text(encoding="utf-8")
    assert "strict** subset" in runtime
    skill = (cp.ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert "§8.1 maps a non-support example" in skill
    assert "§6 maps a non-support example" not in skill
    return "origin union, fail-open scope, strict ceiling, and §8.1 pointer agree"


def test_review_pair() -> str:
    """Guard the shipped example, not the names or domain of consumer projects."""
    from html.parser import HTMLParser

    class Review(HTMLParser):
        def __init__(self):
            super().__init__()
            self.frames = {}
            self.sections = set()

        def handle_starttag(self, tag, attrs):
            values = dict(attrs)
            if tag == "iframe":
                self.frames[values.get("id")] = values.get("srcdoc")
            if tag == "section":
                self.sections.add(values.get("id"))

    examples = {
        "property-ai": ("property-ai-proposal-v02.html", "property-ai-mockup-v02.html"),
        "clinic-referrals": (
            "clinic-referrals-proposal-v01.html", "clinic-referrals-mockup-v01.html"
        ),
    }
    for folder, (proposal, mockup) in examples.items():
        base = cp.ROOT / "docs/examples" / folder
        assert {p.name for p in base.glob("*.html")} == {proposal, mockup}, (
            f"{folder}: expected only the proposal and the standalone mockup"
        )
        view = Review()
        view.feed((base / proposal).read_text(encoding="utf-8"))
        assert {"review", "prototype", "tracker", "phases"} <= view.sections, (
            f"{folder}: missing review tab"
        )
        assert view.frames.get("frame") == (base / mockup).read_text(encoding="utf-8"), (
            f"{folder}: standalone and embedded mockups differ"
        )
        assert view.frames.get("stageframe") or "phases" in view.sections, (
            f"{folder}: progress must work offline"
        )
        for path in base.glob("*.html"):
            assert not re.search("[\u4e00-\u9fff]", path.read_text(encoding="utf-8")), (
                f"{path.name}: English example contains CJK characters"
            )
    index = (cp.ROOT / "docs/examples/README.md").read_text(encoding="utf-8")
    for folder in (*examples, "customer-support"):
        assert folder in index, f"examples index does not mention {folder}"
    return "two English proposal/mockup pairs match embedded copies; index lists examples"


# ---------------------------------------------------------------- (D1) AI prose gate
def test_ai_prose_gate_flags_violating_and_passes_clean() -> str:
    import ai_prose_gate
    root = str(cp.ROOT)
    violating = ai_prose_gate.gate_paths(["templates/fixtures/ai-prose-gate/sample-violating.md"], root=root)
    clean = ai_prose_gate.gate_paths(["templates/fixtures/ai-prose-gate/sample-clean.md"], root=root)
    assert violating == load("templates/fixtures/ai-prose-gate/report-violating.json")
    assert clean == load("templates/fixtures/ai-prose-gate/report-clean.json")
    assert clean["summary"] == {"document_count": 1, "finding_count": 0, "ok": True}
    rules = {f["rule_id"] for f in violating["documents"][0]["findings"]}
    assert rules == {"AI_PROSE_PHRASE", "AI_PROSE_DASH", "AI_PROSE_SKELETON"}, rules
    schema = load("templates/schema/ai-prose-report.schema.json")
    assert cp.validate(violating, schema) == []
    assert cp.validate(clean, schema) == []
    exempt = ai_prose_gate.gate_text(
        "## A\n\nUse `不是流程慢而是規則舊` and `not just a tool but a rule`.\n", "inline.md"
    )
    assert exempt["documents"][0]["findings"] == []
    dash = ai_prose_gate.gate_text("## 進度——評審\n\n正文。\n", "heading.md")
    assert [f["rule_id"] for f in dash["documents"][0]["findings"]] == ["AI_PROSE_DASH"]
    pre = ai_prose_gate.gate_text("Intro text before any heading.\n\n## A\n\n- one\n", "pre.md")
    assert pre["documents"][0]["skeletons"] == ["p", "list"]
    import os
    import tempfile
    handle = tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8")
    try:
        handle.write("## A\n\nbody\n")
        handle.close()
        try:
            ai_prose_gate.gate_paths([handle.name], root=root)
        except ai_prose_gate.GatePathError:
            pass
        else:
            raise AssertionError("path outside --root accepted")
    finally:
        os.unlink(handle.name)
    try:
        ai_prose_gate.parse_patterns({"format": 1}, "bad.json")
    except ai_prose_gate.GateConfigError:
        pass
    else:
        raise AssertionError("malformed pattern pack accepted")
    return "violating sample flags all three rules; clean sample passes; code spans exempt; preamble detected; root confinement enforced; bad config fails closed"


def main() -> int:
    tests = [
        ("B1 undefined failure code is caught", test_undefined_code_is_caught),
        ("B2 child ceiling equality is rejected", test_child_ceiling_equality_rejected),
        ("A1 run-tree replay drift is caught", test_run_tree_drift_is_caught),
        ("A1/C5 step identities resolve through fixtures", test_step_identities_resolve_only_through_fixtures),
        ("A2 binding validity model", test_binding_validity_model),
        ("A3 denial evidence is not vacuous", test_denial_evidence_is_not_vacuous),
        ("C5 child result schema negative cases", test_child_result_schema_negative),
        ("B3 tab rename keeps or drops the draft", test_tab_rename_does_not_inherit_a_draft),
        ("C4 file provenance matches the binding", test_file_provenance_matches_the_binding),
        ("B4/C1/C2 document contracts agree", test_doc_contracts_agree),
        ("Design review example", test_review_pair),
        ("D1 AI prose gate flags violating, passes clean", test_ai_prose_gate_flags_violating_and_passes_clean),
    ]
    for name, fn in tests:
        test(name, fn)

    print("nasty-framework offline fixture tests")
    print(f"root: {cp.ROOT}")
    print()
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print()
    print(f"{passed}/{len(RESULTS)} tests passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
