# Startup wizard: from one job to a delivery plan

Run this as a conversation in the user's language, not a form to fill out. The product owner
explains the business; the agent translates that into design decisions and tests. Do not
implement, install, change pins, publish or deploy during discovery.

## 1. Prepare before asking

- Read the consumer's instructions, existing brief, plans, lock and relevant code read-only.
  Follow the [pin rules](../SKILL.md). If the locked release is unavailable, continue business
  discovery only; mark contract mapping blocked. For a new repo, distinguish proposed paths
  and an unselected release from existing facts. Never inspect secrets or request customer data.
- Read the twelve rules in the skill, then the applicable release's [access](workspaces-and-access.md),
  [storage](storage-and-artifacts.md), [runtime](runtime-and-delegation.md), [tools](mcp-and-policy.md),
  [UX](workbench-ux.md), [extensions](context-and-extensions.md) and [acceptance](acceptance.md)
  guidelines. Check the [wireframes](../templates/wireframes/shell-3tier.html) for a UI project.
  Note what is mandatory, optional or incompatible with existing constraints. Don't make the
  user pick implementation details the contracts already settle.
- If a proposal or plan exists, summarize confirmed decisions and resume at the first unresolved
  question. If both are approved, use the agreed scope rather than interviewing again. If the
  user wants only advice, stay in chat. Never overwrite unrelated work.

## 2. Interview, one decision at a time

Start with what you already know. Ask **one or two related questions per turn**, then wait.
Use the next answer to choose the next question. Skip answered topics. Ask for a sanitized
example, play it back in plain language, and test the exception before recommending a design.

**Progress cue.** On every interview turn, tell the owner roughly how many questions remain—for
example, “Question 3 of about 7 — about 4 open questions left after this one.” Base the estimate
on the uncovered topic rows and unresolved decisions, update it when answers reveal a new area,
and say when the estimate changes. Never promise an exact limit or keep asking without an endpoint;
once the brief covers the topics and decisions, stop interviewing and move to the brief checkpoint.

| Topic | Questions to draw from | Capture |
|---|---|---|
| Outcome | Who does the job today? Walk me through the last time, from trigger to finished result. | Actor, current pain, measurable improvement and how to measure it |
| Business rules | Which source wins if records disagree? What would make a seemingly good result unacceptable? | Inputs, source of truth, rule, exception, expected output |
| Usage | How often, how many people, which devices? What happens if they leave halfway through? | Volume, shared vs personal work, resume and accessibility needs |
| Authority | What can the agent read, draft or change? Who approves sending, and who must never see the result? | Visibility, roles, approvals, audit, retention and a denial case |
| Delivery | What must work on day one? Which systems, deadlines, costs or policies constrain it? | Integration owners, limits, non-goals, launch criteria and unresolved gates |

For example, if a reviewer says “automate decisions,” ask: **“Should the agent draft a decision for review or send it to the applicant? What if a required document is missing?”** If draft-only, exclude delivery tools entirely. If sending is requested, discuss the approver, exact payload, invalidation on edits and failed delivery. Do not interpret a preference as authorization to send.

When the user is unsure, recommend a reversible default with a trade-off. Record it as proposed,
not confirmed. For conflicting answers, name the conflict and ask which rule wins. For unknown
access or spending limits, keep the affected capability blocked. Never invent a success target.

**Brief checkpoint.** Summarize the job, one successful and one rejected example, scope, non-goals,
constraints and open decisions with owners. Ask “Is that the right first release, or what would you change?”
Wait for confirmation. If interrupted, save the partial brief and next question in the proposal draft
when writing is allowed; otherwise give a short resume note in chat. No separate wizard database.

## 3. Produce both review files now

Once the owner confirms the brief, follow the [design review specification](design-review.md).
Unless they requested a different format or advice only, create and verify **both** HTML files in
this turn. Do not stop at a chat summary, Markdown proposal, screenshot or promise to mock it up.
Compare the [example index](../docs/examples/README.md) for format and quality; adapt the owner's
domain and workflows rather than copying an example's names, modules, records or visual style.
The mockup is an offline design artifact, not permission to implement the application.

Adapt the [proposal](../templates/proposal.md), [role/tool matrix](../templates/role-tool-matrix.md)
and [task format](../templates/plan.md) to the product. Sketch proposed tasks in one draft source
for the phase and task tabs. Label the draft unapproved: this is not a delivery commitment.
Use one mockup for the embedded and standalone views. Keep real customer data out.

**Proposal checkpoint.** Open the proposal at its review tab where possible. Give the owner both
files, one workflow to try, the main trade-off, unresolved gates and what was actually tested.
Ask whether to accept the scope for planning, revise it or pause. Wait for an explicit answer.

## 4. Refine the plan and hand off

After scope confirmation, refine the same task source into the delivery plan. Check the requirement
map, owners, evidence, dependencies, rollback and release gates. Mark proposed paths as such.
Regenerate the same two review files; never create a second ledger or a separate tracker page.

**Plan checkpoint.** Return the pair, what the first demonstration will prove, unresolved owner
decisions and the first unblocked task. Ask whether to revise, stop or authorize specific work.
Stop unless separately authorized. Design approval grants no access, spending, external writes
or deployment. On change, keep stable task numbers and reconfirm affected decisions.
