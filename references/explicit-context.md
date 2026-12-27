# Explicit Context (optional capability: `explicit-context`)

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: context-chip.v1 · templates: templates/wireframes/agent-context-timeline.html
<!-- nasty-artefacts end -->

Adopt this capability when your agent console needs the operator to point the
assistant at a specific episode, alert, file or entity **without** filtering the
whole transcript. It is optional: a product whose chat is the only surface does
not adopt it, and adopting products must not leak it into theirs.

The capability has two halves: the **composer** (how context is attached and
shown) and the **bus** (how an event surface hands context to a composer that
may not be mounted yet).

## 1. The composer carries explicit, removable context

- The composer is **one rounded frame** containing a frameless textarea and a
  ghost action row. There is no separate bordered input inside a second box.
- Attached context renders as **removable chips** above the textarea, inside
  the same frame. Each chip names its kind and reference and carries a single
  remove affordance. Removing a chip never discards the typed draft.
- Attachments (files) are chips too, visually distinguished, and are uploaded
  before the turn is sent; the sent message carries only metadata references.
- The send control is enabled when there is a draft **or** an attached chip;
  an attachment-only turn is legitimate.
- Context is **explicit**: nothing is silently attached. A focus/filter bar that
  narrows the whole feed is a different feature and belongs to the transcript,
  not the composer.

| Rule | Requirement |
|---|---|
| Frame | One rounded frame; frameless textarea; ghost icon send and attach. |
| Chips | Removable, one per reference, inside the frame; kind + label visible. |
| Authority | A chip is a reference, never authority; the server re-resolves it on send. |
| Redaction | Chip labels cross the redactor before persist, like message text. |
| Idempotency | A sent turn that clears its chips still carries an idempotency key. |

## 2. The context bus survives an unmounted host

Event surfaces (timelines, alert pages, deep links) hand context to the composer
through a small pub/sub bus, because the composer's host (the rail or drawer)
may be closed when the hand-off happens.

- Pushing a context stores it as **pending** and notifies current listeners.
- The App-level host opens the rail/drawer on the push.
- The composer subscribes and consumes the pending slot **once**; a push that
  arrives while the composer is unmounted is delivered on its next mount, not
  lost and not duplicated.
- The bus carries `{kind, ref_id, label}` only. It never carries authority,
  tool calls or prompts.

## 3. Signals vs episodes

Monitoring **signals** (alerts) belong to the monitoring page. Investigated
**episodes** belong to the agent console. An event surface may offer
"ask the agent" to pull one signal into the chat as context, but the console
must not re-implement the monitoring page as a tab.

## Acceptance

- [ ] Composer is one frame with frameless textarea and ghost controls.
- [ ] Chips are removable; removing one keeps the draft; attachment-only send works.
- [ ] A context pushed while the host is closed lands exactly once on next mount.
- [ ] Chip labels are redacted before persist; the server re-resolves refs on send.
- [ ] The console shows episodes, not a duplicated alerts page.
