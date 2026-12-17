# Proposal: application review assistant

Authoring source, not the final review surface. Follow the [review specification](../references/design-review.md).
Record both HTML paths, the first walkthrough, a blocked case and the verification results.
For each major view, describe the entry point, visible records, actions, effects on other views,
empty/error states and what remains simulated. Embed the standalone mockup and render phase
and task views from one [draft plan](plan.md); no separate tracker deliverable.

**Draft · illustrative only.** Replace this example with the user's answers. Record the project,
owner, framework pin or pending selection, decision date, agreed scope and next question here.

## Decision requested

Should reviewers get a cited draft inside the case workspace, without giving the agent permission
to contact applicants? Today reviewers manually compare each application to policy. Measure median
time to a reviewed draft and the number of unsupported conclusions against a baseline. The review
lead must confirm the baseline, target and pilot sample before the pilot.

## First release

| ID | User need and rule | Observable result |
|---|---|---|
| R1 | A reviewer compares an application with the effective policy. | A draft cites the exact policy version and evidence for each finding. |
| R2 | Missing evidence must not count as a rejection. | The reviewer sees missing items and no decision. No delivery action is available. |
| R3 | A reviewer can leave and resume on another device. | The same authorized draft reopens without rerunning tools. Another workspace cannot read it. |

**Walkthrough.** A reviewer opens a case, checks the policy version and requests a draft. The
agent lists findings beside the source. If evidence is missing, the reviewer sees a checklist
instead. The reviewer edits the draft and remains responsible for the decision outside this app.

**Not included:** applicant messaging, automated decisions and bulk processing.

## Options and trade-offs

A checklist alone costs less but leaves all comparison work to the reviewer. Recommend a cited
draft to reduce that work while preserving human review. Automatic submission introduces an
external effect and is outside this release. Revisit if the pilot shows review is still too slow.

## Architecture and access

Include a labelled architecture diagram naming the recommended clients, application service,
database, file storage, agent harness/runtime, tool gateway/approvals and model-provider boundary.
Mark read/write and approval directions and the trust boundary. If the stack is not approved, label
it as a candidate recommendation with trade-offs. Keep the flow below as supporting detail, not as
the only architecture explanation.

## Ownership and data flow

```text
Reviewer → scoped case view → authorized read of application + policy version
                            → comparison rules → cited findings or missing items
Reviewer → review and save → new private draft version → audit event
Agent    → no path to applicant delivery or final decision
```

- **Product:** policy selection, required evidence, comparison logic and reviewer vocabulary.
- **Framework contracts to implement:** signed membership checks, scoped tools, private versions,
  reconnect and replay, explicit failure states. Identify adopted capabilities and exclusions.
- **Access:** assigned editors can read and save drafts; viewers cannot write. Recheck grants on
  every access. Specify tool effects, approval boundaries and retention in the project's role/tool matrix.
- **Experience:** show evidence beside the draft on desktop, keep a foldable file rail, and open
  sources one at a time on phones. Preserve unsaved edits across view changes.

## Risks, assumptions and review

| Open decision | Owner | Impact until resolved |
|---|---|---|
| Policy version source and conflict rule | Policy lead | No authoritative comparison |
| Retention, sample access and pilot size | Data owner | Synthetic examples only |
| Cost per case and response-time ceiling | Product owner | No paid pilot |

Document expected usage, cost estimate and basis, delivery constraints, migration and fallback.
Use the manual review process if the pilot fails. Record remaining risks and who accepts them.

**Review:** pending. Capture corrections and actual approval here; do not infer permission to build.
