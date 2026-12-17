# Property AI · worked design review

Download either HTML file and open locally. This English-language example uses fictional Hong Kong
rental records and local simulation. It is not a production portal or a template for another
product's colours, terminology, numbers or approval history.

- [Open the proposal at Review](property-ai-proposal-v02.html#review) — eight tabs, including the same
  interactive workbench, functional specification, decision gates, phase progress and task search.
- [Open the standalone workbench](property-ai-mockup-v02.html) — the mockup without proposal navigation.

## What to try

1. **Rent reconciliation → Needs review → Harbour Court 8A**: flag missing evidence and save a
   private draft. Check **Activity log**. The disputed difference stays open; nothing is sent.
2. **Expenses → + Record expense**: preview and confirm a sample expense. Verify the change under
   **Family monthly close** without changing gross rent. Reload to reset the example.
3. **Task tracker**: search for `#17`, expand it and follow a prerequisite. Compare counts with
   **Phase progress**. This is a snapshot of design work, not live engineering progress.

On desktop and tablet the AI sidebar starts folded as a narrow right strip; pick its Agent terminal,
Workspace or AI settings icon to expand it. The assistant uses local rules. Resizing does not test
server-side resume, identity isolation, real document processing or integration safety. See the [design review specification](../../../references/design-review.md)
for the general workflow and the [startup wizard](../../../references/startup-wizard.md) for review gates.
