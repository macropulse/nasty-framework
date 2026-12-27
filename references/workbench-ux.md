# Workbench UX

<!-- nasty-artefacts begin (generated; do not edit) -->
> **Artefacts:** contracts: — · templates: templates/wireframes/shell-3tier.html, templates/ui-invariants.spec.ts
<!-- nasty-artefacts end -->

**Status:** reference contract for the Nasty Framework skill. It defines behavior to implement
and test. It is not evidence that any runtime implements it, and it is not a design-system port.

**Use when:** designing the navigation shell, the document canvas, the AI rail, tab behavior,
quick open, focus and keyboard handling, drafts, or loading/empty/error presentation.

**Related contracts:** [workspaces and access](workspaces-and-access.md),
[storage and artifacts](storage-and-artifacts.md),
[runtime and delegation](runtime-and-delegation.md),
[MCP and tool policy](mcp-and-policy.md),
[context and extensions](context-and-extensions.md).

**Example used throughout:** the synthetic customer-support workbench. Tenant `t_acme`, shared
workspace `ws_cs_1042` ("Customer Support Case"), agent `usr_editor_bo`. The workspace holds a case note, a
ticket export, and a reply draft artifact. A second workspace `ws_cs_1043` belongs to another
team. All identifiers, tickets, and text are synthetic.

---

## 1. The three regions

The workbench is three regions with three different jobs. Merging them is what produces the
"chat app with a file browser bolted on" that nobody can navigate.

| `region_id` | Job | Owns | Must not own |
|---|---|---|---|
| `nav` | Where am I, and how do I get elsewhere | Section launchers, workspace switcher, account/mode controls | Document content, run output |
| `canvas` | One focused object on screen | The active tab's content, its scroll, its drafts | Navigation history, chat stream |
| `rail` | Talking to the agent about the canvas | Composer, run status, worker cards, artifact viewers, file tree | Navigation; it never re-renders the canvas' object |

Rules:

1. The canvas renders exactly one object at a time. A split view is a canvas layout, not two
   canvases, and it must state which pane holds focus.
2. The rail is persistent on desktop: it does not appear and disappear as the reader moves
   between tabs. Reading a new object does not close the conversation.
3. The rail is ambient on mobile: it is a sheet over the canvas, never a route. Navigating in
   the canvas must not unmount the rail or reset its scroll.
4. A workspace route never duplicates the rail: because the Agent Terminal, Settings, and
   secondary tools already live in the persistent rail (desktop/foldable) or bottom drawer
   (phone), the workspace page renders only the workspace files or active document canvas —
   never a nested `Files | Chat | Runs | Settings` mini-rail or a `"Terminal is open in the
   bottom drawer"` placeholder gate.
5. Every region has its own empty state (§10). "Nothing selected" is a rendered state, not a
   blank div.

**Stable names.** `region_id` is `nav`, `canvas`, or `rail`. `surface_id` names a mounted host:
`rail`, `sheet`, `canvas_pane_left`, `canvas_pane_right`. These are UI identifiers only. They are
never authorization inputs; a surface id that reaches a policy check means the design is wrong
(see [workspaces and access](workspaces-and-access.md) §3.2).

---

## 2. One surface, two hosts

Desktop and mobile must mount the same rail component, not two diverged implementations.

**Desktop.** The rail is a column beside the canvas with a tab row of its own: files, chat,
settings. Its tab selection is a local UI preference, persisted, and validated on read — a stale
or hand-edited value falls back to the default tab rather than rendering an empty rail.

**Mobile.** The **Agent Terminal** moves from the desktop rail into a **non-modal bottom drawer**
(a bottom sheet) with snap points `peek`, `half`, and `full`. It opens over the workspace canvas,
not as a separate page or a second terminal. Keep the same session, composer draft, run, and
scroll state when the viewport changes or the drawer collapses and reopens.

| Property | Requirement |
|---|---|
| Modal? | No. No backdrop, no `aria-modal`, no scroll lock. The canvas behind stays scrollable and clickable. |
| Canvas offset | The canvas bottom padding follows the sheet height through one CSS custom property, so the last row is never trapped under the sheet. |
| `peek` | A compact context strip: the attached-entity chips plus a recent-file notice. It is **not** a fake composer. |
| `half` / `full` | The rail. One rail instance, revealed. |
| Keyboard and safe area | Opening the composer raises the drawer and follows the visual viewport so the input and send button stay above the keyboard and the bottom safe area. Closing the keyboard restores the previous snap unless the user chose another one. Do not lock the canvas. |
| Snap ownership | One component owns the snap state; drag, grabber taps, the AI toggle, and the keyboard all write the same state. |
| Drawer chrome | Hide desktop expand/shrink and `×` close buttons on the phone drawer; snap and dismiss via pull-and-drag on the handle header (plus tap-to-step for accessibility). |
| Hidden state | There is no hidden or zero-height sheet. "Collapsed" is `peek`. |

Non-modal is a commitment, not a style: a modal sheet blocks the canvas, steals focus, and traps
keyboard users behind a dialog they did not ask for. If a surface genuinely needs modality, that
is a separate dialog with its own focus trap and its own close affordance.

### Three responsive tiers

Adapt the shell across three viewport tiers rather than collapsing everything below desktop into one phone layout:

| Tier | Width | Navigation & tabs | Agent Terminal host |
|---|---|---|---|
| **Phone** | `< 600px` | Hamburger button opening a left slide-over navigation sidebar; history pager and compact open-tabs pill opening a tab sheet | Bottom slide-up drawer (`translateY`) with drag-handle header and keyboard-inset lifting |
| **Tablet / foldable** | `600–1023px` | Hamburger navigation sidebar with the horizontal open-tabs strip kept visible | Collapsed right-edge rail expanding to a width-capped docked terminal (never a phone bottom drawer) |
| **Desktop** | `>= 1024px` | Inline top navigation and horizontal open-tabs strip | Collapsed right-edge rail or resizable docked right sidebar |

### Viewport containment and scroll isolation

- Lock the shell root and split body to the dynamic viewport (`100dvh`, `overflow: hidden`) with `min-height: 0` through the terminal and transcript flex chain.
- Auto-scrolling chat transcripts must scroll only the transcript container itself (never `scrollIntoView()` across ancestor containers) so opening or streaming in the Agent Terminal never scrolls the top navigation bar or open-tabs strip out of view.
- Horizontally scrollable boards or wide tables inside the locked shell must sit in a flex-column host (`overflow: hidden; min-width: 0`) with a bounded inner scroller (`width: 100%; overflow-x: auto; touch-action: pan-x pan-y`), never inside a block container with `overflow-x: hidden`.

### Zero-duplication chrome, composer scope, and grouped model picker

- Omit redundant visible caption labels on navigation and open-tabs bars (rely on accessible landmark labels) and do not duplicate the open-terminal button in the open-tabs strip when a right-edge rail or bottom drawer launcher is present.
- Single-header rule for nested entity views: when an entity shell renders a unified header (`Entity / Section`), embedded child views must not render a second title banner or nested horizontal padding; keep one left alignment edge across header and body cards.
- Compact entity navigation on phones and compact foldables (`<= 720px`) stays a top-bar button rather than a permanent left sidebar: place the entity switcher and section menu dropdown button together on the left of one compact row (with any scope/environment toggle on the right), opening the section list as an overlay dropdown.
- Keep the collapsed right-edge rail limited to the open panel's own tabs and primary shortcuts in the exact same order, and use uniform icon sizes and square hit targets across all rail and panel-header action buttons (stroke-matched SVGs, not mixed Unicode glyphs and SVGs).
- Allow resizing the docked desktop rail up to 50% of viewport width (capped so the canvas stays usable); keep the Agent Terminal header to one fixed-height, non-wrapping row with a dropdown session switcher and action parity between docked and full-screen modes without duplicating dock/close buttons, placing secondary telemetry such as token usage inside the capabilities or settings view.
- Dense multi-filter toolbars (such as boards or tables) should keep at most two rows visible on phone (title + `Filters (N)` toggle on row 1; primary scope/entity picker on row 2), collapsing secondary filters behind the toggle.
- Embed workspace and environment scope controls directly inside the chat composer input box so active context stays visible where the operator types without consuming extra header rows.
- Group selectable models in the model picker by provider and routing tier (using labeled option groups) rather than presenting a flat ungrouped list.
- An agent console's internal sections (chat / episodes / …) live in the rail's existing header tab row, never a second stacked strip below it; the rail header is the single tab bar for the panel.
- Keep monitoring **signals** (alerts) in the monitoring page and investigated **episodes** in the agent console. An event surface may offer "ask the agent" to pull one signal into the chat as context, but the console must not re-implement the monitoring page as a tab (see the optional `explicit-context` and `episode-timeline` capabilities).

### Spatial budget and layout invariants

Qualitative words ("compact", "aligned", "clean") drift across implementations. Pair the rules
above with the annotated three-tier wireframe
([`templates/wireframes/shell-3tier.html`](../templates/wireframes/shell-3tier.html)) and the
executable geometry checks
([`templates/ui-invariants.spec.ts`](../templates/ui-invariants.spec.ts)):

| Surface | Hard budget |
|---|---|
| Reference viewports | Test all three tiers: desktop `1440×900`, foldable `700×840`, phone `390×844` |
| Sibling control collisions | `0` overlapping interactive controls (`overlapX > 2px && overlapY > 2px`) |
| Entity header & content gutter | Single unified header; `abs(header.left - firstCard.left) <= 2px`; `0` visible nested `.page-title` banners |
| Rail & header icon buttons | Uniform square hit target (e.g. `28×28px`) with stroke-matched `16×16` SVGs |
| Compact entity bar (`<= 720px`) | Single row (`[Entity ▾] [Section ▾]` left, scope toggle right); section list opens as an overlay dropdown |
| Docked desktop rail resize | Resizable up to `50%` of viewport width, capped so the canvas remains usable |
| Phone multi-filter toolbar | At most `2` visible rows (`<= 96px`) by default; secondary filters behind `Filters (N)` |
| Horizontal board scroll | Flex-column host (`overflow: hidden; min-width: 0`) + inner scroller where `scrollLeft` advances `0 -> >0` |
| Workspace route | `0` nested rail tablists or `"open in bottom drawer"` placeholder gates |
| Compact mobile/tablet controls | Top bar `46px` (phone `44px`); icon/menu/pager controls `30–36px`; open-tabs strip `38px` with `28px` tabs; drawer rows `<=36px` |
| Live-tail transcript | Programmatic tail jumps are instant (`scroll-behavior: auto`) and retry across two frames + a short timeout; a send re-arms scroll-to-latest; reaching the bottom stamps the read receipt |

### Mount once, hide the pane

Every rail container renders the same component, and the component mounts its panes once:

- switching rail tabs hides a pane; it does not unmount it;
- a canvas tab switch does not unmount the rail;
- a chat stream keeps streaming and keeps its scroll while the reader is on the files pane;
- the sheet's snap change is a CSS/style state, not a re-mount.

A remount that drops a streaming response, a scroll position, or a half-typed prompt is a
regression, not a refresh.

---

## 3. Two tab systems, deliberately

App tabs and file tabs look similar and behave differently. Keep them in separate stores with
separate restoration rules; the most common failure is one store doing both jobs.

| Aspect | App tabs (`kind = entity`) | File tabs (`kind = document`) |
|---|---|---|
| Addresses | A navigable entity: a section, a case, a report, a story | A workspace-relative `path` in one `workspace_id` |
| Identity | `tab_key = "<kind>:<entity_id>"`, e.g. `case:case_1042` | `tab_key = "<workspace_id>/<path>"` |
| URL | **URL is the source of truth.** The strip follows the URL | Not in the URL; a query parameter may point at one, it does not own the strip |
| Restoration | `lastHref` per tab, so returning returns to where the reader left | Restored per browser session, revalidated against metadata |
| Scope | The tenant's navigation | One workspace; switching workspace changes the file strip |
| Back/forward | Browser history drives the strip | Does not participate in browser history |
| Preview tabs | Yes, at most one | Yes, at most one |
| Close semantics | Closing the active tab moves the page (§4) | Closing the active tab activates a neighbour; the canvas never shows a closed document |

Rules:

1. A file tab is addressed by `(workspace_id, path)`, but its draft, scroll, and identity belong
   to `file_id`. A rename of the **same** `file_id` to a new path re-points the tab to the new
   path and keeps the tab, its scroll position, and its unsaved draft; it must not open a
   duplicate tab for the same `file_id`. If a **different** `file_id` now resolves at a path the
   tab was showing, that is not a rename: the tab is revalidated on activation and must not
   inherit the former file's draft, scroll, or dirty state.
2. Storage scope is per browser session, not global: two windows must not fight over which
   documents are open. Durable "recent files" is a separate, explicit list.
3. Tab state is a projection. Losing it may cost convenience; it must never grant access. A
   restored tab is re-authorized on activation; a `WORKSPACE_FORBIDDEN` response closes the tab
   with a plain explanation and does not silently retry.
4. Tab counts are bounded. At the cap, evict oldest-unpinned first and show **one** dismissible
   notice naming what was dropped. Never evict the active tab and never evict silently.

---

## 4. App tabs: the URL is the truth

The strip follows the route; links never have to remember to talk to a tab store.

### Opening

| Case | Behavior |
|---|---|
| Nav launcher | Opens or activates the section tab |
| Entity link inside content (case row, search result, bookmark) | Opens `kind:entity_id`, labelled by the entity, not by the raw URL |
| Link inside a generated artifact or report | Opens the target tab; it does not pass through an intermediate view |
| Deep link or reload on a tab-managed route | The tab exists after load even though nothing was clicked |
| Malformed or unknown entity id | Falls back to the owning section tab with a plain "not found" notice. Never an unlabelled tab, never a blank canvas |
| Re-tap of an already open entity | Activates. No duplicate, no reorder |
| Repeated launcher + sync in the same tick | The second call is a no-op |

### Switching and history

- A tab remembers `lastHref`; activating it returns there.
- Back/forward on desktop changes the route and the strip follows.
- The back **gesture** on a phone walks the reader's tab history, not the browser's URL history.
- Prev/next buttons step through the reader's visit history and skip closed tabs.

### Closing

| Case | Behavior |
|---|---|
| Close active tab | The neighbour becomes active **and the page moves with it** |
| Close a background tab | The page does not move |
| Close the last tab | Show the empty canvas. Do **not** push a route, and do not resurrect the closed page on the next sync |
| Close others | Pinned tabs survive |
| Middle-click | Same as close |

The "page moves with the tab" rule exists because the opposite produces a page with no tab
behind it — the reader cannot get back and the strip lies about what is on screen.

### Pinning

One pinned home tab (the default landing surface) is a good default. Pinned tabs are exempt from
"close others" and from eviction. A pin is a per-reader preference, not shared workspace state.

---

## 5. File tabs

File tabs carry the reader's editing context, so their rules are stricter than app tabs'.

- One tab per `(workspace_id, path)`. Opening an already-open path activates it.
- At most **one preview tab** per file store. A single click in the tree, a search result, or an
  agent-created file opens as preview; the next preview open replaces it in place. A double
  click, an explicit pin, or the first edit makes it permanent.
- Opening a permanent tab never downgrades it to preview.
- Preview is a visual distinction only (for example, italic label). It is not a security state
  and it is not a different renderer.
- Switching workspace swaps the strip. A file tab is never shown under the wrong
  `workspace_id`.
- Rename handling: a rename event that keeps `file_id` re-points the tab in place and preserves
  its draft, scroll, and pin state. A path that now resolves to a different `file_id` is a new
  document: revalidate the tab on activation and start clean, with no inherited draft. A
  watcher's delete of the old path must be recognized as the second half of a rename, not as an
  agent deletion, or the tab closes under the reader mid-edit.

---

## 6. Quick open and launchers

Quick open is the keyboard path to any file in the current workspace. It is a retrieval surface,
not a second file tree.

- Source entries from the same list the tree shows, after the same hide rules. Hidden and system
  files never reach the palette.
- Rank: exact match and prefix first, then word-boundary matches, then subsequence matches;
  tie-break by recent modification time. Keep the ranker pure and unit-testable — no DOM, no
  network.
- Match on the display title **and** the workspace-relative path; say which surface matched so
  the row can highlight it. CJK titles match by code point, so one path serves both scripts.
- Show the folder next to the title. Two files named `notes.md` in different folders must be
  distinguishable before the reader presses Enter.
- Enter opens; the open follows the preview rule (§5) unless the palette was invoked for an
  explicit open. Escape closes the palette and restores focus to the element that had it.
- The palette never shows entities it cannot authorize. An entry that disappeared from the list
  because of a role change disappears from the palette on the next open, not on the next reload.

---

## 7. Focus, keyboard, and not stealing the reader's typing

This is the section most implementations get wrong, and the failure is invisible in a demo.

### Auto-open must not steal focus

An agent writes a file, or a watcher reports a change. The workbench may surface it. It may not
take the cursor.

| Rule | Detail |
|---|---|
| `focus_policy` | Every external open declares `activate` or `highlight_only`. Auto-open defaults to `highlight_only`. |
| Typing grace | If the reader typed in the last ~2 s, or the active element is a text input, textarea, contenteditable, or combobox, the open is `highlight_only`. |
| Distraction | `highlight_only` opens a preview, marks the tab or row, and **does not** change the active tab or move the page. |
| Persistence | A highlight clears when the reader activates or closes the tab. It does not animate forever. |
| Never | Never focus an agent-created surface while the reader is mid-edit. Never move the canvas under a reader who is reading a different object. |

The test is mechanical: focus the editor, type, have a tool write a file, and assert that the
active element and the active tab are unchanged.

### Keyboard

- One keyboard map, documented, with no single-character global shortcuts while a text field has
  focus.
- Open/close the rail, open quick open, close the current tab, and step tabs are the minimum set.
  Each has a visible menu equivalent — a shortcut with no discoverable command is not a feature.
- Tab order follows visual order: nav → canvas → rail. The rail is reachable by keyboard even
  when it is a sheet.
- `Escape` closes the topmost transient surface (palette, overflow menu, sheet drag) and no
  other. It never cancels a run. Cancelling a run is an explicit, separate action
  ([runtime and delegation](runtime-and-delegation.md) §7).
- Focus is never trapped by a non-modal sheet. If focus is trapped, the surface was modal and
  should say so.

### Accessibility baseline

- Every interactive element has a discernible name; icon-only buttons carry an accessible label.
- State changes that matter (verbosity "saved", "run failed", "tab evicted") are announced
  politely; continuous stream updates are not announced token by token.
- Live regions are used for status, never for the whole transcript.
- Focus indicators survive re-theming (§11). A theme that removes the focus ring fails the
  contract.
- Reduced-motion preference disables non-essential transitions, including sheet drag animation
  and tab highlight pulses.

---

## 8. Drafts and external-change conflicts

The workbench is where a reader's uncommitted text lives. Treat it as data.

- Each open document tab may register an unsaved buffer: `draft_state` is one of `clean`,
  `dirty`, `saving`, `conflict`, `error`.
- The buffer registers on first keystroke, clears on save, close, or revert, and survives tab
  switching because the tab is hidden, not unmounted.
- A document that gains a buffer is pinned automatically: an edited preview tab must not be
  silently replaced by the next preview open.
- An external change to a dirty document never overwrites the buffer. The surface asks, with the
  two real options: load the new version (discard the buffer, after an explicit click) or keep
  mine (the buffer stays, the incoming version is recorded as pending). No auto-merge, no "last
  write wins".
- A save conflict is a version conflict, not a UI conflict: the save fails with the storage
  contract's `VERSION_CONFLICT` and the current `version_id`, and the reader chooses.
- A draft is bound to a `file_id` and the `version_id` it was opened at, not to a path. Renaming
  the same file keeps the draft; a different file arriving at the old path starts clean.
- Closing a dirty tab, or leaving the page, warns once and names the document. Closing a clean
  tab never warns.
- Drafts are per reader, not shared. A draft never lands in the workspace as a file until it is
  saved; a saved file carries the acting `actor_id`.

If the web surface is read-only, say so in the code and in the UI: keep the buffer registry as
the seam an editor plugs into, and do not pretend a dirty state exists. An honest read-only
viewer is better than a fake editing affordance.

---

## 9. Live and replay in the workbench

The canvas and the rail render a projection of runtime state, not a second copy of it. Both live
and replay feed the same projection function
([runtime and delegation](runtime-and-delegation.md) §9).

- `delivery_mode` is `live` or `replay`. It is display metadata only; `run_id`, `parent_run_id`,
  `tool_call_id`, `artifact_id`, `event_id`, and `seq` are identical in both modes.
- Replaying a run re-renders persisted records. It never re-executes a tool, re-sends a message,
  or re-publishes an artifact.
- Reconnect restores the canvas and the rail from the last cursor. A gap returns `REPLAY_GAP`
  (run) or `SYNC_GAP` (workspace files) and triggers a bounded resync; the UI shows "refreshed"
  rather than silently rebuilding.
- A visible surface that was hidden keeps living: the report's frame, its scroll, and its
  document stay mounted while the reader is on another tab. Returning reveals; it does not
  reload.
- Scroll memory is per tab and per surface. Restoring a tab restores its position; a replay of
  the same run does not replay scroll animations.
- Disconnecting the view is not cancelling the run. Unmounting a component must not send a
  cancel. If a run's tab is closed while the run continues, the rail shows the run as still
  running with a link back to it.

---

## 10. Loading, empty, partial, and error states

Every region and every viewer needs all four. A missing state becomes a blank rectangle, and a
blank rectangle reads as "broken".

| `view_state` | When | What the surface shows |
|---|---|---|
| `loading` | First fetch in flight | A skeleton with the object's real shape, or a labelled spinner after a short delay. Never a blank that could be "empty" |
| `ready` | Content present | The object |
| `empty` | Request succeeded, nothing exists | A one-line explanation plus the single most likely next action |
| `partial` | Content arrived incomplete (budget, truncation, missing rows, child failure) | The content plus an explicit "incomplete" banner naming what is missing |
| `error` | Request failed with a stable code | The plain reason, the code for support, and one retry action |
| `unavailable` | The object exists but its bytes or schema cannot be served | The artifact's fallback: title, reason, download link if any |

Rules:

1. An empty file is never rendered as an empty table; a failed fetch is never rendered as empty.
   `ARTIFACT_UNAVAILABLE` and a genuinely empty result look different
   ([storage and artifacts](storage-and-artifacts.md) §6 and §10).
2. A `partial` result says so at render time, not in a footnote. Silent truncation presented as
   complete is a correctness bug.
3. Retry is bounded and idempotent; a retry loop that hammers a failing service is a bug.
4. Error copy names the object and the action, not the stack. The stable code is shown small and
   copyable.
5. An unsupported artifact type or schema version degrades to a text summary plus a download
   link. It never renders blank and never executes a fallback script.
6. A revoked grant closes the surface with `GRANT_REVOKED` and stops rendering privileged data
   as if it were live ([workspaces and access](workspaces-and-access.md) §5.3).

---

## 11. Theme separation

Behavior and appearance must be separable, or every theme becomes a behavioral fork.

| Layer | Contents | Applies | Must not |
|---|---|---|---|
| Behavior contract | Regions, tab rules, focus policy, draft rules, state machine | Every theme, every viewport | Depend on a color, a font, or a spacing value |
| Tokens | Color, surface, border, typography, spacing, radius, blur, motion durations | One theme | Encode meaning that the behavior depends on |
| Components | Structure and semantics | Every theme | Read theme values in logic |

Rules:

1. A theme is a token set, not a component rewrite. Swapping the theme changes tokens only.
2. Semantic colors are part of the contract, not the brand: success, warning, danger, and
   informational colors are distinct from the primary accent and are never re-mapped by a
   re-theme. A theme that paints errors in the accent color has removed a signal.
3. A token may change a shape; it may not change a hit target below the minimum, a focus ring
   below contrast, or a keyboard behavior.
4. Any shipped theme must pass the accessibility baseline in §7 at the same thresholds as the
   default theme. Contrast and focus visibility are acceptance criteria, not taste.
5. One theme is a worked example, not a framework default. Do not bake a visual identity into
   the contract, and do not copy a vendor's stylesheet into the reference.
6. i18n and layout direction are not themes. Strings live in locale catalogs, both locales are
   tested, and a layout that only works in one script is a bug. Truncation, pluralization, and
   number/date formatting are contract surface.

---

## 12. Failure behavior

| Condition | Code | Effect |
|---|---|---|
| Tab restored for an object the actor cannot read | `WORKSPACE_FORBIDDEN` or `WORKSPACE_NOT_FOUND` | Close the tab; explain; do not retry |
| Tab restored for a deleted file | `FILE_NOT_FOUND` | Close the tab or show a tombstone with a restore hint; never render empty content |
| Stored tab path is stale but the `file_id` still resolves | `PATH_STALE` | Re-point to the current path; keep the tab and its draft |
| Deep link entity does not exist or is malformed | `DEEP_LINK_UNRESOLVED` | Fall back to the owning section tab with a notice |
| Tab cap reached | `TAB_EVICTED` (notice) | Evict oldest unpinned; show one dismissible notice |
| Quick-open entry vanished between render and open | `FILE_NOT_FOUND` | Close the palette; refresh the list once |
| Auto-open requested while the reader is typing | `FOCUS_DEFERRED` (no error surfaced) | Open as `highlight_only`; no focus change |
| External change to a dirty document | `DRAFT_CONFLICT` | Ask; never overwrite the buffer |
| Save against a stale version | `VERSION_CONFLICT` | Return current `version_id`; reader chooses |
| Preview surface cannot render the type | `PREVIEW_UNSUPPORTED` | Fallback text plus download; never blank |
| Artifact backing data missing | `ARTIFACT_UNAVAILABLE` | Render unavailable with a reason |
| Event cursor gap on reconnect | `SYNC_GAP` / `REPLAY_GAP` | Bounded resync; say so |
| Projection cannot reconstruct stable IDs | `INCOMPLETE_PROJECTION` | Show the reason; never invent IDs |
| Session grant revoked while a surface is open | `GRANT_REVOKED` | Close stream and surface; stop rendering privileged data |
| Auth/policy service unavailable | `POLICY_UNAVAILABLE` | Fail closed; show a retry that actually re-checks |

A UI failure never becomes a silent no-op, and it never becomes a success animation.

---

## 13. Acceptance check

**Setup**

- Tenant `t_acme`, two workspaces: `ws_cs_1042` (editor `usr_editor_bo`) and `ws_cs_1043`.
- `ws_cs_1042` holds `notes/support-case.md`, `exports/tickets.csv`, and a table artifact
  `art_tickets_01` backed by the CSV.
- One open session with a settled run, plus a second run that can be replayed.
- Desktop viewport and a phone viewport with a keyboard-capable emulator.

**Checks**

1. Open the workbench. Confirm `nav`, `canvas`, `rail` are present, the rail's default tab is
   the conversation, and each of the three regions has its own empty state before anything is
   opened.
2. Open `case:case_1042`. Confirm one tab, labelled by the case, and that re-opening it from a
   second launcher activates rather than duplicates.
3. Reload on the same route. Confirm the tab exists after load and returns to its `lastHref`.
4. Press back, then forward. Confirm the route changes and the strip follows in both directions.
5. Open `notes/support-case.md` with a single click. Confirm a preview tab; open
   `exports/tickets.csv` with a single click and confirm the preview is **replaced**, not added.
   Double-click the CSV and confirm it becomes permanent.
6. Open quick open, type a query matching a CJK title and an ASCII path. Confirm both appear,
   ranked as specified, and that hidden/system files are absent.
7. Focus the note's editor and type. Trigger an agent write that creates
   `notes/support-case-followup.md`. Confirm the new file appears as a highlight or preview, that
   the active element and active tab are unchanged, and that nothing scrolled.
8. Wait past the typing grace window and repeat the agent write. Confirm it may now activate.
9. Type into the note, then change the file out of band. Confirm the surface offers "load new"
   and "keep mine", that the buffer survives, and that no text was overwritten.
10. Close the dirty tab. Confirm exactly one warning naming the document. Save first, then close,
    and confirm no warning.
11. Close the active tab on desktop. Confirm the neighbour takes over **and** the page moves.
    Close the last tab and confirm the empty canvas stays, and that a later sync does not
    resurrect the closed route.
12. On the phone viewport: open the Agent Terminal drawer using its button, without requiring a
    drag. Snap through `peek` → `half` → `full`. Confirm the exposed canvas still scrolls and
    accepts taps at `peek` and `half`, and its bottom padding follows the drawer height. Confirm
    `peek` shows context chips, not a fake composer. On a phone with an on-screen keyboard, focus
    the composer and verify that the input and send button remain visible above the keyboard and
    safe area. Close the keyboard, collapse the drawer, and reopen it; the draft and session remain.
13. Switch rail tabs while a run is streaming, and switch canvas tabs mid-stream. Confirm the
    stream continues, its scroll is kept, and no re-mount occurred.
14. Reconnect the session and replay the second run. Confirm identical `run_id`, `tool_call_id`,
    and `artifact_id` values, correct `seq` order, no duplicated cards, `delivery_mode = replay`,
    and that no tool was re-executed.
15. Remove `exports/tickets.csv` out of band and refresh the artifact view. Confirm
    `ARTIFACT_UNAVAILABLE` with a reason, not an empty table.
16. Revoke `usr_editor_bo`'s grant on `ws_cs_1042` while a note tab and an open stream are
    active. Confirm the stream closes, the tab closes, and no privileged content keeps
    rendering.
17. Apply a second theme. Confirm behavior is unchanged (repeat checks 5, 7, 11, and 12),
    semantic colors still differ from the accent, and the focus ring and contrast still meet the
    baseline.
18. Type into `notes/support-case.md`, then rename the same `file_id` to `notes/support-case-intake.md`.
    Confirm the tab re-points and the draft survives. Then replace the old path with a different
    `file_id` and activate that tab: confirm it revalidates and shows no inherited draft.

**Pass criteria**

- One object per canvas, one persistent rail, one mounted instance per host.
- URL drives app tabs; paths drive file tabs; the two never share a store.
- Auto-open never steals focus or moves the page while the reader is typing or editing.
- Drafts survive tab switches and are never overwritten by external changes.
- Live and replay produce the same projection with the same stable IDs.
- Every region and viewer has explicit loading, empty, partial, error, and unavailable states.
- A theme changes tokens only; behavior, keyboard, and accessibility are identical.
