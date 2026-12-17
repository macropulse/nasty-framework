# Customer Support Case — duplicate charge (synthetic)

> Synthetic fixture for the Nasty Framework acceptance example. No real customer, ticket, or
> account data. Names, numbers, and message text are invented.

**Case:** `case_1042` · **Workspace:** `ws_cs_1042` · **Queue:** Billing escalations
**Opened:** 2026-12-05T09:12:00Z · **Owner:** `usr_owner_ana` · **Editor:** `usr_editor_bo`

## Reported issue

The customer says the annual plan was charged twice on 2026-12-01. They want one charge refunded
and confirmation that the renewal date did not move.

## Facts on file

- Two authorizations for the same amount, 41 seconds apart, same merchant descriptor.
- The second authorization settled; the first is still pending at the processor.
- Plan renewed on the original date; no seat change in the last 90 days.
- Ticket `TCK-1042-04` is the escalated refund request; `TCK-1042-01` is the duplicate report.

## Policy check

Refund window is 30 days from settlement. The charge settled 6 days ago, so the window is open.
Do not promise a refund before the duplicate is confirmed by the processor.

## Working reply draft

Thanks for flagging this. We can see two authorizations for the same amount. The second one
settled and the first is still pending, so we are confirming the duplicate with our processor
before reversing the settled charge. Your renewal date has not changed. We will update you within
two business days.

## Open questions

1. Did the processor void the pending authorization, or will it expire on its own?
2. Should the reply mention the 30-day window explicitly, or only if the customer asks?
3. Is a goodwill credit appropriate if the pending authorization takes more than five days?
