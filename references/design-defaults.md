# Design defaults (optional capability: `design-defaults`)

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: templates/design-defaults-checklist.md
<!-- nasty-artefacts end -->

Adopt this capability for a new product surface or theme that has no owner-supplied design system yet. It records the visual defaults that read as a generated dashboard, the rule for departing from them, and the delivery check that proves the screen was actually looked at. It is optional: an existing design system, brand guide or owner brief overrides it, and a departure is a decision, not a defect.

These defaults follow the theme separation in [workbench-ux](workbench-ux.md) §11: tokens first, components read tokens only.

## 1. Shape and radius

- Components of different sizes use different radius steps; a large surface and a small control never share one radius.
- Nested corners stay concentric: the inner radius tracks the outer radius minus the gap between them.
- Do not turn every button and tag into a pill; reserve pill corners for status pills and avatars.
- Same-kind components share one radius token.

## 2. Spacing and whitespace

- Spacing values come from the scale 4, 8, 12, 16, 24, 32 and 48px; no arbitrary spacing.
- Space inside a group is smaller than the space between groups.
- Text never touches a card edge; card padding is a token.
- Do not leave large empty areas that carry no grouping or focus.

## 3. Alignment and layout

- Headings, body text, icons and buttons share the same alignment edges.
- Icons share one size, stroke width and text gap. Menu depth is shown by indentation, not by colour or size alone.
- Do not render every block as an equal-weight card; vary size and span by purpose.

## 4. Type and hierarchy

- Each region has one clear focal point.
- Do not bold all text; body copy stays regular, and helper text is quieter but still legible.
- Key numbers are emphasised, and numeric columns align on the same edge.

## 5. Colour and decoration

- Do not default to blue-purple gradients or glow effects.
- Do not put a coloured background chip behind every icon.
- Reduce card-inside-card nesting and repeated borders; at most one bordered or elevated surface level per view.
- Shadows stay soft and light.
- State is never conveyed by colour alone: pair it with text, icon or shape ([workbench-ux](workbench-ux.md) §7).
- One accent hue family with at most two accent steps. Success, warning, danger and informational colours keep the workbench semantics ([workbench-ux](workbench-ux.md) §11).

## 6. Product identity

- Do not reuse a generic landing-page template; let the product's purpose choose layout and density ([design review](design-review.md)).
- Use realistic content: no invented data, metrics or features.
- Brand, typography and interaction style stay consistent across screens.
- Microcopy adds information: no sentence that repeats a heading or a label.

## 7. Tokens before screens

1. Write the token set first: colour, spacing, radius, typography and motion ([workbench-ux](workbench-ux.md) §11). Each token carries a name and a use.
2. Components read tokens; a literal colour, radius or spacing inside a component is a bug unless it encodes data.
3. The token set is the review artefact: screens are compared to tokens, not to taste.

## 8. Departures are recorded decisions

Any departure (brand gradient, oversized radius, a second accent family) is recorded in the proposal's decisions with owner, scope and reason. A reviewer does not file taste-only notes: a note cites a token rule or asks the owner for a decision.

## 9. Delivery check before handover

- Open the actual page in a browser; code inspection alone never counts as a pass.
- Capture desktop, tablet and phone screenshots.
- Walk the checklist in [`templates/design-defaults-checklist.md`](../templates/design-defaults-checklist.md) on those screenshots: radius, spacing, alignment, focal points, decoration, information density, colour, multi-viewport behaviour and product identity.
- Fix every failure, re-capture and re-check. Repeat until clean.
- Run this alongside the "Before handing over" step in [design review](design-review.md).

## 10. Acceptance

- [ ] Token set exists before component layout and covers colour, spacing, radius, typography and motion.
- [ ] Radius steps follow component size; nested corners stay concentric; no default pill buttons.
- [ ] Spacing comes from the 4/8/12/16/24/32/48px scale; intra-group spacing is smaller than inter-group spacing.
- [ ] One focal point per region; no blanket bold; key numbers aligned.
- [ ] No default blue-purple gradient or glow; no colour chip behind every icon; no card-inside-card; soft shadows.
- [ ] State has a signal beyond colour.
- [ ] Content is realistic: no invented data, metrics or features.
- [ ] Desktop, tablet and phone screenshots examined and the checklist re-run after fixes.
- [ ] Recorded departures list owner, scope and reason.
