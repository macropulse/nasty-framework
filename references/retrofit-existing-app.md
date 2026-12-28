# Retrofitting the workbench shell onto an existing application

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: templates/retrofit-invariants.spec.ts
<!-- nasty-artefacts end -->

This chapter covers the one case the wireframes do not solve for you: adopting the
shell inside an application that already has navigation, a sidebar, a composer or
global CSS. The first attempt usually misses for reasons that are predictable, so
they are catalogued here as rules instead of taste.

## Why first-pass adoption misses

1. **Region mapping from habit.** Implementers map "navigation" to whatever the
   host app already uses (a left sidebar, an inline bar) and keep the hamburger
   from the old layout as a decorative toggle. On a tier where the mapped region
   is always visible, the toggle becomes a no-op and users report it as broken.
2. **Grouped navigation overflow.** The tier table assumes navigation fits in top
   level sections. Real applications carry grouped or nested entries (per-lesson,
   per-document lists). Hiding those groups on wide viewports removes the only
   path to them; the hamburger then has nothing honest to open.
3. **Folded state treated as decoration.** The collapsed right-edge rail is a
   contract state, not an aesthetic option. Implementations collapse the rail to
   `display: none` plus an expand button in the top bar, which loses pane context
   and adds a second, redundant affordance.
4. **Legacy CSS leakage.** Host applications ship global selectors (`nav`, `main`,
   `aside`, `button`, layout wrappers) that keep applying to the new shell nodes:
   stray `margin-top`, `position: sticky`, `margin: auto` on grid items, old
   breakpoints. The shell then renders offset, un-stretched or scrollable and the
   defect is misread as a layout bug in the new code.
5. **Undeclared stacking order.** Shell regions overlap (bottom drawer, backdrop,
   slide-over, palette). Without a declared ladder, later DOM order wins and the
   drawer paints above an open menu.
6. **Silent media failure.** Continuous-scroll document pages lazy-load; when an
   asset is missing the section renders as a blank box with no state, which users
   report as "blank page" rather than "failed asset".

## Rules

### Navigation completeness

- The hamburger (or equivalent menu button) opens the **complete** navigation,
  including grouped and nested entries, on **every** tier. It is never a no-op.
- Inline top navigation on the desktop tier carries top-level sections only.
  If the application's navigation exceeds top-level sections, the slide-over
  carries the full tree and the inline bar duplicates sections only.
- A tier whose navigation is already fully inline may hide the menu button, but
  only when every entry is reachable from that inline bar or from open tabs.

### Collapsed right-edge rail

- Collapsed means a **folded icon strip** pinned to the right edge (44px wide by
  convention), one icon per rail pane. Selecting a folded icon expands the rail
  and switches to that pane.
- The collapse control lives in the rail header. The top bar carries no rail
  expand button; the folded strip is the expand affordance.
- Folded state is per session only; it is not persisted across reloads unless the
  product explicitly chooses to.

### Composer frame

- The composer is a framed box: textarea plus an in-box control row (attachment,
  scope selector, send). The send control sits inside the box, not beside or
  below it. Context chips render inside the frame above the textarea.

### Shell stacking ladder

Declared order, lowest to highest, and verified by hit-tests not by inspection:

1. canvas and rail content
2. phone bottom drawer
3. menu backdrop
4. slide-over navigation
5. quick-open palette

### Legacy CSS audit (mandatory before first deploy)

- Grep the host stylesheet for selectors that match shell nodes: `nav`, `main`,
  `aside`, `header`, `button`, and any layout wrapper class the shell reuses.
- For each match, add an explicit reset in the shell layer (`margin`, `position`,
  `display`, `z-index`) rather than deleting the host rule.
- Re-run the geometry invariants below after every CSS change; offsets and
  stretch failures are regressions, not cosmetics.

### Continuous-scroll media

- The first one or two pages of a continuous document stream load eagerly; later
  pages stay lazy.
- A failed page asset renders a visible failure notice inside its section and
  keeps any machine-transcribed text below readable. Never a silent blank box.

## One-shot adoption checklist

1. Map regions (nav / canvas / rail) from the tier table, per tier, before coding.
2. Confirm the menu button opens the full grouped navigation on every tier.
3. Implement the folded rail as the collapsed state; no top-bar expand button.
4. Frame the composer with in-box controls and send.
5. Apply the stacking ladder and hit-test each overlap.
6. Run the legacy CSS audit and add resets.
7. Eager-load the first pages; add the media failure state.
8. Add the geometry invariants (below) to the product's test suite and run them
   against the built artifact, not the mockup.
9. Verify on three viewports representing the tiers, with the menu and rail open.
10. Only then deploy; keep the invariants in CI so future CSS edits cannot
    silently reintroduce offsets.

## Geometry invariants

`templates/retrofit-invariants.spec.ts` carries the checkable form of these
rules: menu flush offset under the top bar at three tiers, shell scroll
containment, folded strip width and visibility, in-box send control, stacking
hit-tests, and the media failure notice. Adopt it alongside
`templates/ui-invariants.spec.ts`.