# Episode Timeline (optional capability: `episode-timeline`)

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: timeline-event.v1 · templates: templates/wireframes/agent-context-timeline.html
<!-- nasty-artefacts end -->

Adopt this capability when your product tracks **investigated episodes** (or any
ordered event history) that the operator may want to pull into the assistant as
context. It is optional and pairs with `explicit-context`; a product with no
episode/run history does not adopt it.

## 1. A timeline is a projection, not a store

- Render events from the durable store in **chronological order**, newest first
  or oldest-first but never mixed; state the order in the header.
- Each row is a read-only projection: status pill, title, occurrence time,
  optional scope labels. Scope labels are presentation only.
- The timeline never mutates an event. Resolution, escalation and notes happen
  in their own surfaces and re-project here.

## 2. Per-row actions

Every row may offer at most:

- **Add as context** — produces a `context-chip.v1` (`source: "timeline"`) and
  hands it to the composer bus. This is the only way a timeline row reaches the
  chat.
- **Open** — navigate to the row's detail surface.

A row must not offer arbitrary mutation buttons; if a row needs one, that is a
detail surface, not a timeline.

## 3. Status vocabulary

Map your internal statuses onto the presentation set
`firing / warning / open / resolved / done` (see
`templates/schema/timeline-event.schema.json`). Do not invent per-product colors
for the same meaning; meaning is fixed, value changes per theme.

## Acceptance

- [ ] Timeline renders ordered rows from the store with a stated order.
- [ ] Each row offers only "add as context" and/or "open".
- [ ] "Add as context" produces a chip via the bus and switches to the chat.
- [ ] Statuses map onto the fixed vocabulary; no ad-hoc colors per meaning.
