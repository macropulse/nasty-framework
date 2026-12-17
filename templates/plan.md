# Plan: application review assistant

Use this as the single editable source for both progress and task tabs of the
[design review](../references/design-review.md). Draft during proposal review; refine the same
IDs after scope approval. Render in place, without a standalone tracker or implied authorisation.

Illustrative draft. Replace examples with confirmed decisions, link the reviewed proposal and
record the framework pin. Rules: synthetic inputs only until cleared; no sending or live rollout.
Target files below are proposed, not discovered. Keep task IDs stable and log dated evidence under tasks.

## Stage map and gates

| Stage | Purpose | GO requires | Rollback |
|---|---|---|---|
| S0 Scope | Agree on examples and access | Owner review | Revise brief |
| S1 Demonstration | Review one draft safely | Positive and negative checks | Disable draft entry point |
| S2 Pilot readiness | Verify the experience | Independent evidence and owner decision | Continue manual reviews |

## Todos

### Stage S0: Scope

- [ ] 1. OWNER SIGN-OFF GATE: confirm policy, data boundaries and success measures (R1–R3)
  - Owner: Product owner and data owner
  - Depends on: none
  - Target files: `docs/role-tool-matrix.md`, reviewed proposal
  - Acceptance: Confirm authoritative policy, missing-item rule, reader and editor rights, retention, pilot thresholds and exclusions.
  - Tests/evidence: Dated decisions plus one complete and one incomplete synthetic application with expected results.

### Stage S1: Demonstration

- [ ] 2. Demonstrate a cited draft and an incomplete case (R1, R2)
  - Owner: Review workflow team
  - Depends on: 1
  - Target files: `review/compare`, `tests/review`
  - Acceptance: Confirm binding before reads. Cite policy and evidence versions or show missing items without a decision. No delivery tool is exposed or callable.
  - Tests/evidence: Failing then passing examples, including stale binding and attempted send; verify no external effects.
- [ ] 3. Save and resume a private draft (R3)
  - Owner: Workspace team
  - Depends on: 2
  - Target files: `workspace/drafts`, `tests/resume`
  - Acceptance: Editor save creates a new version. Reconnect preserves identifiers; replay makes zero tool calls. Viewer write and cross-workspace read fail without state changes.
  - Tests/evidence: Compare live and replay projections, invocation counts and redacted denial records.

### Stage S2: Pilot readiness

- [ ] 4. Verify reviewer journeys and fallback (R1–R3)
  - Owner: Independent verifier
  - Depends on: 2, 3
  - Target files: `tests/journeys`, `docs/acceptance.md`
  - Acceptance: Verify approved test build and authenticated flows at desktop, foldable and phone sizes. Confirm manual fallback and compare measured outcomes with agreed limits.
  - Tests/evidence: Record build, environment, interactions, redacted captures and metrics separately from offline checks. Mark inaccessible environments blocked.
- [ ] 5. OWNER SIGN-OFF GATE: decide whether to request a pilot (R1–R3)
  - Owner: Product owner
  - Depends on: 4
  - Target files: `docs/acceptance.md`
  - Acceptance: Owner records the decision, residual risks, cost cap and rollback owner. No automatic deployment.
  - Tests/evidence: Dated review against the proposal and unresolved blockers.

## Final verification wave

- [ ] F1. Trace every approved requirement to a result and check the applicable framework acceptance cases.
- [ ] F2. Verify evidence contains no private records and no unapproved action occurred.
