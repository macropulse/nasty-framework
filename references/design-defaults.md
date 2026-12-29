# Design defaults (optional capability: `design-defaults`)

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: templates/design-defaults-checklist.md
<!-- nasty-artefacts end -->

Adopt this capability for a new product surface or theme that has no owner-supplied design system yet. It records the visual defaults that read as a generated dashboard, and the rule for departing from them. It is optional: an existing design system, brand guide or owner brief overrides it, and a departure is a decision, not a defect.

## 1. Defaults a new surface starts from

Unless the owner's brief, brand system or an existing app shell says otherwise:

- Spacing uses a 4px base with an 8px layout rhythm, and only spacing tokens are used.
- Radii come from three steps: 6px for controls, 8–12px for surfaces, and pill (999px) for status pills and avatars only. A card radius of 20px or more is a deviation.
- One accent hue family with at most two accent steps. Success, warning, danger and informational colors keep the workbench semantics ([workbench-ux](workbench-ux.md) §11) and are not re-mapped.
- One UI sans family (system UI unless the brand supplies one) and one mono family for code. Type sizes come from a type scale.
- One icon set: stroke-matched SVG with one viewBox and one stroke width. Emoji never stand in for an icon. Icon-only buttons keep an accessible name ([workbench-ux](workbench-ux.md) §7).
- At most one bordered or elevated surface level per view: no card inside a card. Group with spacing or dividers instead.
- No decorative gradients by default, in particular no purple-to-blue hero background. Data encoding may use a color scale; chrome does not.
- Microcopy adds information: no sentence that repeats a heading, a label, or explains the obvious control.

## 2. Tokens before screens

1. Write the token set first: color, spacing, radius, typography and motion ([workbench-ux](workbench-ux.md) §11). Each token carries a name and a use.
2. Components read tokens; a literal color or radius inside a component is a bug unless it encodes data.
3. The token set is the review artefact: screens are compared to tokens, not to taste.

## 3. Departures are recorded decisions

Any departure (brand gradient, oversized radius, a second accent family) is recorded in the proposal's decisions with owner, scope and reason. A reviewer does not file taste-only notes: a note cites a token rule or asks the owner for a decision.

## 4. Review checklist

[`templates/design-defaults-checklist.md`](../templates/design-defaults-checklist.md) carries the per-screen checklist. Every row is a token question or a screen fact, not a preference; unresolved rows go to the owner as decisions.

## 5. Acceptance

- [ ] Token set exists before component layout and covers color, spacing, radius, typography and motion.
- [ ] Radii stay inside the three-step scale except recorded deviations.
- [ ] Spacing values are multiples of 4px.
- [ ] One icon family; no emoji icons; icon-only buttons carry accessible names.
- [ ] No card-inside-card nesting in the reviewed screens.
- [ ] No decorative gradients except recorded deviations.
- [ ] Accent steps at most two; semantic colors unchanged.
- [ ] Recorded deviations list owner, scope and reason.
