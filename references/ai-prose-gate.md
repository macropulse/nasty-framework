# AI prose gate (optional capability: `ai-prose-gate`)

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: ai-prose-report.v1 · templates: templates/ai-prose-patterns.json, templates/fixtures/ai-prose-gate/sample-violating.md, templates/fixtures/ai-prose-gate/sample-clean.md
<!-- nasty-artefacts end -->

Adopt this capability when agent-written Markdown reaches a person: proposal copy, report text, saved answers, release notes. Telling a model to "sound human" in a prompt does not hold; a gate that blocks the publish job does. This capability turns the usual tells of machine-written copy into deterministic, testable rules.

The gate is offline and stdlib-only. The same document and pattern pack always produce the same findings.

## 1. Scope

- Rules apply to Markdown prose a person will read.
- Front matter, fenced code blocks, inline code, link targets and HTML comments are exempt from phrase and dash scanning.
- The gate does not judge facts, tone, or who wrote the text. It checks three mechanical shapes only.
- A missing or malformed pattern pack, an unreadable document, or a path outside the declared root fails closed (`AI_PROSE_CONFIG`, `AI_PROSE_PATH`) with exit code 2; it never passes silently.

## 2. Rules

| Rule | Code | Fails when |
|---|---|---|
| Banned constructions | `AI_PROSE_PHRASE` | A pattern in the pack matches body text |
| Em dash density | `AI_PROSE_DASH` | A heading contains an em dash, or a section of 80+ anchored words exceeds 2 dash runs per 100 words |
| Skeleton repetition | `AI_PROSE_SKELETON` | Two adjacent sections share a skeleton, or three or more sections use one skeleton only |

### 2.1 Banned constructions

The list lives in [`templates/ai-prose-patterns.json`](../templates/ai-prose-patterns.json): paired contrastives (「不是…而是…」, 「不僅…更…」), stock connectors (「總而言之」, 「綜上所述」, 「值得注意的是」, 「由此可見」, 「眾所周知」) and their common English equivalents. Matching is case-insensitive for Latin text; a Chinese pair may span up to 24 characters but never a sentence terminator or a line break. The pack is data: adding or trimming a pattern is a template edit, not a code change. The shipped pack carries Traditional forms; add Simplified variants to the same pack when copy is written in Simplified Chinese.

Flagged shapes include `不是…而是`, `不僅…更`, `總而言之`, and stock Latin phrases such as `not just … but`, `in conclusion`, `delve into`, `leverage`, `seamless`, `robust`.

### 2.2 Em dash density

- Any em dash (U+2014) in a heading fails. Headings name the section; they do not need a rhetorical pause.
- Body text: a contiguous run of U+2014 counts as one dash run. An anchored word is one CJK character or one Latin/number token.
- A section with at least 80 anchored words fails when its dash runs per 100 words exceed the configured limit (default 2.0). Shorter sections are skipped so captions and labels are not punished.
- Both numbers come from the pattern pack (`dash_per_100_words`, `min_words_for_density`), never from an inline constant in the checker.

### 2.3 Section skeletons

A section is the text under an ATX heading, up to the next heading; text before the first heading is a preamble section when it has any content, titled `(preamble)`. Its skeleton is the ordered list of block kinds after the exemptions are removed, joined by `+`: `p` for a paragraph, `list`, `table`, `quote`; consecutive blocks of one kind collapse to one entry; a heading-only section is `empty`.

- Two adjacent non-empty sections must not share a skeleton; heading-only (`empty`) sections are skipped by the adjacency check.
- A document with three or more sections must not use a single skeleton throughout.
- This is the "change the skeleton, not the synonyms" rule from the publishing workflow. Fixing a flagged section means re-blocking it (table, list, quote, shorter claim), not swapping words inside the same shape.

## 3. Running the gate

```bash
python3 scripts/ai_prose_gate.py docs/proposal.md
python3 scripts/ai_prose_gate.py docs/*.md --json > ai-prose-report.json
python3 scripts/ai_prose_gate.py --patterns templates/ai-prose-patterns.json docs/plan.md
```

- Exit code 0: no findings. 1: one or more findings; do not publish. 2: configuration or path error.
- `--json` prints the `ai-prose-report.v1` document defined by [`templates/schema/ai-prose-report.schema.json`](../templates/schema/ai-prose-report.schema.json). Keep it as a build artefact; [`templates/fixtures/ai-prose-gate/`](../templates/fixtures/ai-prose-gate/) contains a failing and a clean report.
- Without `--json`, one line per finding names the rule, line and matched text, plus a summary.
- `--root` confines resolved document paths to a directory. Wire the gate into the publish job before the job can call anything a reader sees.

## 4. Rewrite, do not launder

A passing gate is necessary, not sufficient. Swapping a banned phrase for a synonym inside the same paragraph shape still reads generated; the skeleton rule only bites when a section is genuinely re-blocked. Rewrite the section around what it must let the reader decide, then re-run the gate. Do not delete a pattern from the pack to silence a document unless the change is reviewed like any other contract change.

## 5. Acceptance

- [ ] `python3 scripts/ai_prose_gate.py templates/fixtures/ai-prose-gate/sample-violating.md` exits 1 and reports at least one finding for each rule.
- [ ] `python3 scripts/ai_prose_gate.py templates/fixtures/ai-prose-gate/sample-clean.md --json` exits 0 and matches `templates/fixtures/ai-prose-gate/report-clean.json`.
- [ ] A heading containing an em dash fails; an em dash inside inline code or a fenced block does not.
- [ ] A malformed pattern pack exits 2 with `AI_PROSE_CONFIG`, never 0.
- [ ] `python3 -B scripts/check_package.py` and `python3 -B scripts/test_package.py` pass.

## 6. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| Banned construction matched | `AI_PROSE_PHRASE` | Report section, line and matched text; exit 1; block publication |
| Em dash in a heading or above the density limit | `AI_PROSE_DASH` | Report the section and line; exit 1; block publication |
| Adjacent duplicate or single shared skeleton | `AI_PROSE_SKELETON` | Report the second section; exit 1; block publication |
| Pattern pack missing, malformed, or missing a required limit | `AI_PROSE_CONFIG` | Exit 2 before scanning; do not scan with a partial pack |
| Document unreadable or outside the declared root | `AI_PROSE_PATH` | Exit 2; name the path; scan nothing |
