#!/usr/bin/env python3
"""Deterministic, offline publishing gate for agent-written Markdown copy.

Implements the optional `ai-prose-gate` capability defined in references/ai-prose-gate.md.
Stdlib only; Python 3.9+.

Exit codes:
  0  no findings
  1  one or more findings (do not publish)
  2  configuration (`AI_PROSE_CONFIG`) or path (`AI_PROSE_PATH`) error
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
from typing import Iterable, Sequence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATTERNS = ROOT / "templates" / "ai-prose-patterns.json"

ATX_HEADING_RE = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
FENCE_OPEN_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})(.*)$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
INLINE_CODE_RE = re.compile(r"(`+)(?!`)(?:(?!\n\n).)+?(?<!`)\1(?!`)", re.DOTALL)
REF_DEF_RE = re.compile(r"(?m)^[ \t]{0,3}\[[^\]\n]+\]:[ \t]*\S+.*$")
INLINE_LINK_RE = re.compile(r"(!?\[[^\]\n]*\])\([^)\n]*\)")
AUTOLINK_RE = re.compile(r"<https?://[^>\s]+>")
BARE_URL_RE = re.compile(r"https?://[^\s)\]>]+")

WORD_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]|[A-Za-z0-9]+")
DASH_RUN_RE = re.compile(r"\u2014+")
LIST_MARKER_RE = re.compile(r"^(?:[-*+]\s+|\d+[.)]\s+)")


class GateConfigError(Exception):
    """Raised when the pattern pack is missing, malformed, or incomplete."""


class GatePathError(Exception):
    """Raised when a document path is missing, unreadable, or outside --root."""


@dataclass(frozen=True)
class CompiledPattern:
    id: str
    language: str
    label: str
    regex: re.Pattern[str]


@dataclass(frozen=True)
class PatternPack:
    version: str
    dash_per_100_words: float
    min_words_for_density: int
    min_sections_for_skeleton_diversity: int
    patterns: tuple[CompiledPattern, ...]


@dataclass
class Section:
    title: str
    heading_stripped: str
    heading_line: int
    has_heading: bool
    body_lines: list[tuple[int, str]]
    skeleton: str = "empty"


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def parse_patterns(raw: object, source: str) -> PatternPack:
    if not isinstance(raw, dict):
        raise GateConfigError(f"{source}: pattern pack must be a JSON object")
    if not _is_int(raw.get("format")) or raw.get("format") != 1:
        raise GateConfigError(f"{source}: unsupported or missing format (expected 1)")

    limits = raw.get("limits")
    if not isinstance(limits, dict):
        raise GateConfigError(f"{source}: missing required limits object")

    dash_limit = limits.get("dash_per_100_words")
    min_words = limits.get("min_words_for_density")
    min_sections = limits.get("min_sections_for_skeleton_diversity")

    if not _is_number(dash_limit) or dash_limit < 0:
        raise GateConfigError(f"{source}: invalid or missing limits.dash_per_100_words")
    if not _is_int(min_words) or min_words < 0:
        raise GateConfigError(f"{source}: invalid or missing limits.min_words_for_density")
    if not _is_int(min_sections) or min_sections < 1:
        raise GateConfigError(f"{source}: invalid or missing limits.min_sections_for_skeleton_diversity")

    raw_patterns = raw.get("patterns")
    if not isinstance(raw_patterns, list) or not raw_patterns:
        raise GateConfigError(f"{source}: missing or empty patterns list")

    compiled: list[CompiledPattern] = []
    seen_ids: set[str] = set()
    for index, item in enumerate(raw_patterns):
        if not isinstance(item, dict):
            raise GateConfigError(f"{source}: pattern #{index} must be an object")
        pid = item.get("id")
        regex_text = item.get("regex")
        if not isinstance(pid, str) or not pid.strip():
            raise GateConfigError(f"{source}: pattern #{index} missing non-empty id")
        if pid in seen_ids:
            raise GateConfigError(f"{source}: duplicate pattern id {pid!r}")
        if not isinstance(regex_text, str) or not regex_text:
            raise GateConfigError(f"{source}: pattern {pid!r} missing non-empty regex")
        try:
            pattern = re.compile(regex_text, re.IGNORECASE)
        except re.error as exc:
            raise GateConfigError(f"{source}: invalid regex in pattern {pid!r}: {exc}") from exc
        seen_ids.add(pid)
        compiled.append(
            CompiledPattern(
                id=pid,
                language=str(item.get("language", "")),
                label=str(item.get("label", pid)),
                regex=pattern,
            )
        )

    return PatternPack(
        version=str(raw.get("version", "")),
        dash_per_100_words=float(dash_limit),
        min_words_for_density=int(min_words),
        min_sections_for_skeleton_diversity=int(min_sections),
        patterns=tuple(compiled),
    )


def load_patterns(path: Path | str | None = None) -> PatternPack:
    target = Path(path) if path is not None else DEFAULT_PATTERNS
    try:
        text = target.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise GateConfigError(f"cannot read pattern pack {target}: {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise GateConfigError(f"malformed JSON in pattern pack {target}: {exc}") from exc
    return parse_patterns(raw, str(target))


def _blank_keep_newlines(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match.group(0))


def _strip_link_target(match: re.Match[str]) -> str:
    label = match.group(1)
    pad = " " * (len(match.group(0)) - len(label))
    return label + pad


def strip_markdown(text: str) -> str:
    """Strip exempt Markdown constructs while preserving exact line counts."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")

    # 1. YAML front matter at very top of file. A leading --- thematic break with
    #    no key: line inside is not front matter and stays in scope.
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() in ("---", "..."):
                if any(re.match(r"^[A-Za-z0-9_-]+\s*:", line) for line in lines[1:idx]):
                    for clear_idx in range(0, idx + 1):
                        lines[clear_idx] = ""
                break

    # 2. Fenced code blocks (``` or ~~~)
    fence_char: str | None = None
    fence_len = 0
    for idx, line in enumerate(lines):
        if fence_char is None:
            m = FENCE_OPEN_RE.match(line)
            if m:
                marker, info = m.group(1), m.group(2)
                if marker[0] == "`" and "`" in info:
                    continue
                fence_char = marker[0]
                fence_len = len(marker)
                lines[idx] = ""
        else:
            lines[idx] = ""
            if re.match(
                rf"^[ \t]{{0,3}}{re.escape(fence_char)}{{{fence_len},}}[ \t]*$",
                line,
            ):
                fence_char = None
                fence_len = 0

    cleaned = "\n".join(lines)
    # 3. HTML comments
    cleaned = HTML_COMMENT_RE.sub(_blank_keep_newlines, cleaned)
    # 4. Inline code spans
    cleaned = INLINE_CODE_RE.sub(_blank_keep_newlines, cleaned)
    # 5. Reference link definitions
    cleaned = REF_DEF_RE.sub(_blank_keep_newlines, cleaned)
    # 6. Link targets (keep visible link label)
    cleaned = INLINE_LINK_RE.sub(_strip_link_target, cleaned)
    # 7. Autolinks and bare URLs
    cleaned = AUTOLINK_RE.sub(_blank_keep_newlines, cleaned)
    cleaned = BARE_URL_RE.sub(_blank_keep_newlines, cleaned)
    return cleaned


def count_words(text: str) -> int:
    return len(WORD_RE.findall(text))


def _classify_block(block_lines: Sequence[str]) -> str:
    first = block_lines[0].lstrip()
    if first.startswith("|"):
        return "table"
    if LIST_MARKER_RE.match(first):
        return "list"
    if first.startswith(">"):
        return "quote"
    if ATX_HEADING_RE.match(block_lines[0]):
        return "h"
    return "p"


def _compute_skeleton(body_lines: Sequence[tuple[int, str]]) -> str:
    blocks: list[list[str]] = []
    current: list[str] = []
    for _lineno, line in body_lines:
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
        else:
            current.append(line)
    if current:
        blocks.append(current)

    if not blocks:
        return "empty"

    kinds: list[str] = []
    for block in blocks:
        kind = _classify_block(block)
        if not kinds or kinds[-1] != kind:
            kinds.append(kind)
    return "+".join(kinds)


def _split_sections(orig_lines: Sequence[str], stripped_lines: Sequence[str]) -> list[Section]:
    sections: list[Section] = []
    current: Section | None = None

    for lineno, (orig_line, stripped_line) in enumerate(zip(orig_lines, stripped_lines), 1):
        m = ATX_HEADING_RE.match(stripped_line)
        if m:
            if current is not None:
                if current.has_heading or any(line.strip() for _, line in current.body_lines):
                    sections.append(current)
            orig_match = ATX_HEADING_RE.match(orig_line)
            title = orig_match.group(2).strip() if orig_match else m.group(2).strip()
            current = Section(
                title=title,
                heading_stripped=m.group(2).strip(),
                heading_line=lineno,
                has_heading=True,
                body_lines=[],
            )
        else:
            if current is None:
                current = Section(
                    title="(preamble)",
                    heading_stripped="",
                    heading_line=lineno,
                    has_heading=False,
                    body_lines=[],
                )
            current.body_lines.append((lineno, stripped_line))

    if current is not None:
        if current.has_heading or any(line.strip() for _, line in current.body_lines):
            if not current.has_heading:
                for lineno, line in current.body_lines:
                    if line.strip():
                        current.heading_line = lineno
                        break
            sections.append(current)

    for sec in sections:
        sec.skeleton = _compute_skeleton(sec.body_lines)
    return sections


def gate_document(text: str, path_label: str, pack: PatternPack | None = None) -> dict:
    active_pack = pack if pack is not None else load_patterns()
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    stripped = strip_markdown(normalized)
    orig_lines = normalized.split("\n")
    stripped_lines = stripped.split("\n")

    sections = _split_sections(orig_lines, stripped_lines)
    findings: list[dict] = []
    seen_phrases: set[tuple[str, int, str]] = set()

    for sec in sections:
        # (a) Banned constructions in section body
        body_text = "\n".join(line for _, line in sec.body_lines)
        if body_text:
            for pat in active_pack.patterns:
                for match in pat.regex.finditer(body_text):
                    line_offset = body_text[: match.start()].count("\n")
                    lineno = sec.body_lines[line_offset][0]
                    dedupe_key = ("AI_PROSE_PHRASE", lineno, pat.id)
                    if dedupe_key in seen_phrases:
                        continue
                    seen_phrases.add(dedupe_key)
                    matched_text = " ".join(match.group(0).split())[:120]
                    excerpt = orig_lines[lineno - 1].strip()[:160]
                    findings.append(
                        {
                            "rule_id": "AI_PROSE_PHRASE",
                            "pattern_id": pat.id,
                            "section": sec.title,
                            "line": lineno,
                            "matched": matched_text,
                            "excerpt": excerpt,
                        }
                    )

        # (b) Em dash in heading
        if sec.has_heading and "\u2014" in sec.heading_stripped:
            findings.append(
                {
                    "rule_id": "AI_PROSE_DASH",
                    "section": sec.title,
                    "line": sec.heading_line,
                    "matched": "em dash in heading",
                    "excerpt": orig_lines[sec.heading_line - 1].strip()[:160],
                }
            )

        # (b) Em dash density in section body
        body_words = count_words(body_text)
        dash_runs = len(DASH_RUN_RE.findall(body_text))
        if (
            body_words >= active_pack.min_words_for_density
            and dash_runs * 100 > active_pack.dash_per_100_words * body_words
        ):
            dash_line = sec.heading_line
            for lineno, line in sec.body_lines:
                if "\u2014" in line:
                    dash_line = lineno
                    break
            rate = dash_runs * 100.0 / body_words
            matched_desc = (
                f"{dash_runs} em dash runs in {body_words} words "
                f"({rate:.2f}/100 > {active_pack.dash_per_100_words:g}/100)"
            )[:120]
            findings.append(
                {
                    "rule_id": "AI_PROSE_DASH",
                    "section": sec.title,
                    "line": dash_line,
                    "matched": matched_desc,
                    "excerpt": orig_lines[dash_line - 1].strip()[:160],
                }
            )

    # (c) Skeleton repetition checks across sections
    skeletons = [sec.skeleton for sec in sections]
    for idx in range(1, len(sections)):
        curr = sections[idx]
        prev = sections[idx - 1]
        if curr.skeleton != "empty" and curr.skeleton == prev.skeleton:
            findings.append(
                {
                    "rule_id": "AI_PROSE_SKELETON",
                    "section": curr.title,
                    "line": curr.heading_line,
                    "matched": f"adjacent duplicate skeleton: {curr.skeleton}"[:120],
                    "excerpt": orig_lines[curr.heading_line - 1].strip()[:160],
                }
            )

    if len(sections) >= active_pack.min_sections_for_skeleton_diversity and len(set(skeletons)) == 1:
        findings.append(
            {
                "rule_id": "AI_PROSE_SKELETON",
                "section": "(document)",
                "line": 1,
                "matched": f"all {len(sections)} sections share skeleton: {skeletons[0]}"[:120],
                "excerpt": orig_lines[0].strip()[:160] if orig_lines else "",
            }
        )

    findings.sort(key=lambda item: (item["line"], item["rule_id"], item["matched"]))
    return {
        "path": path_label,
        "words": count_words(stripped),
        "section_count": len(sections),
        "skeletons": skeletons,
        "findings": findings,
    }


def _build_report(documents: list[dict]) -> dict:
    finding_count = sum(len(doc["findings"]) for doc in documents)
    return {
        "contract": "ai-prose-report.v1",
        "documents": documents,
        "summary": {
            "document_count": len(documents),
            "finding_count": finding_count,
            "ok": finding_count == 0,
        },
    }


def gate_text(text: str, path_label: str, pack: PatternPack | None = None) -> dict:
    return _build_report([gate_document(text, path_label, pack=pack)])


def _resolve_document_path(raw_path: str, root_resolved: Path | None) -> Path:
    candidate = Path(raw_path)
    if root_resolved is not None and not candidate.is_absolute():
        resolved = (root_resolved / candidate).resolve()
    else:
        resolved = candidate.resolve()
    if root_resolved is not None:
        try:
            resolved.relative_to(root_resolved)
        except ValueError as exc:
            raise GatePathError(f"path outside root ({root_resolved}): {raw_path}") from exc

    if not resolved.is_file():
        raise GatePathError(f"unreadable or missing file: {raw_path}")
    return resolved


def gate_paths(
    paths: Iterable[str | Path],
    patterns_path: Path | str | None = None,
    root: Path | str | None = None,
) -> dict:
    pack = load_patterns(patterns_path)
    raw_list = [str(p) for p in paths]
    if not raw_list:
        raise GatePathError("at least one document path is required")

    root_resolved: Path | None = None
    if root is not None:
        root_resolved = Path(root).resolve()
        if not root_resolved.is_dir():
            raise GatePathError(f"root directory does not exist: {root}")

    # Validate and read all paths before scanning any document (fail closed).
    loaded: list[tuple[str, str]] = []
    for raw_path in raw_list:
        resolved = _resolve_document_path(raw_path, root_resolved)
        try:
            text = resolved.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise GatePathError(f"cannot read document {raw_path}: {exc}") from exc
        loaded.append((raw_path, text))

    documents = [gate_document(text, raw_path, pack=pack) for raw_path, text in loaded]
    return _build_report(documents)


def _format_text_report(report: dict) -> str:
    lines: list[str] = []
    for doc in report["documents"]:
        for finding in doc["findings"]:
            lines.append(
                f"{doc['path']}:{finding['line']} {finding['rule_id']} "
                f"[{finding['section']}] {finding['matched']}"
            )
    summary = report["summary"]
    doc_word = "document" if summary["document_count"] == 1 else "documents"
    finding_word = "finding" if summary["finding_count"] == 1 else "findings"
    status = "OK" if summary["ok"] else "FAIL"
    lines.append(
        f"summary: {summary['document_count']} {doc_word}, "
        f"{summary['finding_count']} {finding_word} ({status})"
    )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic, offline publishing gate for agent-written Markdown copy."
    )
    parser.add_argument("paths", nargs="*", help="Markdown documents to scan")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit ai-prose-report.v1 JSON")
    parser.add_argument("--patterns", type=Path, default=None, help="Path to pattern pack JSON")
    parser.add_argument("--root", type=Path, default=None, help="Confine resolved paths to this directory")
    args = parser.parse_args(argv)

    try:
        report = gate_paths(args.paths, patterns_path=args.patterns, root=args.root)
    except GateConfigError as exc:
        print(f"AI_PROSE_CONFIG: {exc}", file=sys.stderr)
        return 2
    except GatePathError as exc:
        print(f"AI_PROSE_PATH: {exc}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(_format_text_report(report))

    return 0 if report["summary"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
