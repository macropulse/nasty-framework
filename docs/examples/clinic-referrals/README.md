# Clinic Referrals · worked design review

An English-language, synthetic outpatient referral workspace used as a second design-review reference alongside Property AI. It is not a production clinical application or a template for clinical content.

- [Open the proposal at Review](clinic-referrals-proposal-v01.html#review) — eight tabs with the interactive workbench, clinical rules, architecture, acceptance, phase progress and task tracker.
- [Open the standalone workbench](clinic-referrals-mockup-v01.html) — the mockup without proposal navigation.

## What to try

1. **Referrals → Missing information → REF-2043**: open the referral, draft a missing-information request and save the draft. Check **Activity** — nothing is sent and the data stays local.
2. **Referrals → Urgent → REF-2042**: mark the referral triaged, then book an appointment. Confirm the new visit appears on **Schedule**.
3. **Scope selector → Cardiology**: verify that Overview, Referrals, Documents and the assistant scope narrow together.
4. **AI sidebar**: on desktop/tablet the right rail starts folded as a 48px strip; pick Agent terminal, Workspace or AI settings to expand it. On phone widths, drag the bottom drawer handle upward.

All patient names, referrals, documents and schedules are fictional. The prototype uses local rules, has no network calls and resets on reload. See the [examples index](../README.md) for how this differs from Property AI and the customer-support fixture set.
