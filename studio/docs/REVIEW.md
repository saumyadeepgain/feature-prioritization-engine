# Review and pilot workbook

## Prototype acceptance checks

These are the acceptance checks for the target browser. On 30 December 2026, an actual Chromium 158 headless browser tested the local private and public HTML using network-blocked contexts at 1440 × 1000 and 390 × 844. All 19 subviews, six method dialogs, the functional workflows below, keyboard focus, downloads, imports, and persistence passed. Fixes: Retrieval Lab domain selection no longer collides with Document.domain; route/subtab focus and named dialogs work; active mobile nav items remain visible. No external requests or uncaught JS errors in the final suite. This is not a live deployment or complete accessibility certification.

| Area | Action | Expected result |
|---|---|---|
| Navigation | Switch across all six sidebar entries and open How it works. | Heading, method and active project agree. Close returns to the demo. |
| Sitefold | Reset the sample. Review Glazing delivery before and after approving Window schedule. | Approval is unavailable while blocked. Reissuing the prerequisite reopens any approved dependent work. |
| Sitefold | Set Window schedule to follow Glazing delivery. | Cycle rejected. No schedule change. |
| Sitefold | Try “vendor deliveries”, then a nonsense phrase. | First query selects procurement, second should request another phrase. |
| DeliveryIQ | Set review capacity to 10% and export a CSV. | 1,861 data rows. The queue includes 134 late deliveries. Row IDs refer to the evaluation export. |
| DeliveryIQ | Enter more sellers than items in Score an order. | The inline form rejects it. |
| Meterdesk | Switch to Office Jerry. Import examples/meter.csv, then try one with a missing hour. | Last hour wins at Jerry. Sample produces 144 matched test hours. Gapped imports are refused. |
| Cartscope | Import examples/funnel.csv, select Mobile and set lift to 3. | 4,273 per arm. Test decision is separate from this sample size. |
| Cartscope | Give an idea a half-week cost and reduce the budget. | Selected effort must stay within the limit. |
| Hisaab | Set up a fresh group with three names and charge ₹100 to all three. | First share is ₹33.34, the others are ₹33.33. Marking transfers clears net balances. |
| Retrieval Lab | Filter legal and switch cutoff from 1 to 10. | Recall cannot decrease for any individual query under a larger cutoff. |
| General | Check 390px phone and 1366px desktop views. Tab through forms, export files and reopen the demo. | Controls are reachable. Tables can scroll. Check browser-specific storage behaviour. |

## Product requirements and release priorities

### Sitefold

**Decision owner** — design coordinator. A site supervisor needs to know which revision is actionable. The vendor needs a reliable prerequisite and delivery window. The coordinator must be able to reverse the decision when a revision changes.

**Main journey** — add drawing → assign owner → set date → connect delivery → connect site work → review → approve or request changes → issue revision → inspect new dependency dates. Show the full chain alongside current status. The activity feed makes reversals visible.

**Alternatives for discovery** — ask teams to demonstrate email, messaging, spreadsheets and their current construction management system. Compare how quickly each reveals the latest approved revision, affected vendor and installation date. Do not infer competitor capabilities from marketing materials. The prototype tests a specific hypothesis that a visible dependency is more valuable than another reminder.

**First release** — owner, revisions, due dates, one prerequisite, local intent routing and confirmation of parsed meeting actions. **Next experiment** — compare dependency-first and list-first navigation. **Later** — support multiple predecessors, calendars, uploaded drawing versions, role-based approvals, notifications and shared storage only after privacy and permission review.

**Pilot target** — 10–15 interviews across roles. Begin with the most recent delay and trace who was waiting for whom. Ask what a false warning costs. Invite volunteers to compare two equivalent synthetic review tasks. Record completion time and unauthorised approval attempts. Avoid client drawings or names.

### Hisaab

**Decision owner** — person reconciling a hostel group. A group member should be able to verify their share before recording an external payment. The group needs a way to correct an entry and understand which month the expense belongs to.

**Main journey** — create group → set budget → choose participants → add payment → review ledger → calculate suggested settlements → record manual transfer. Removing a mistaken entry recomputes balances. Removing a previously settled expense may create a reverse balance. Use a fictitious example to explain why.

**Alternatives for discovery** — compare current notes, calculator, group messages or a shared-expense tool with a three-person example. Count taps, time to reach the correct balance, and errors on partial participation.

**Pilot target** — first observe five small groups in moderated sessions. If the critical flows succeed, invite 30–50 volunteers to a dated trial. Record the share of groups completing their first split and returning in week two. Stop and investigate if any amount is assigned to the wrong person. Local storage alone cannot measure cohort retention. Collect logs with consent in the supplied template.

### Cartscope

**Decision owner** — checkout PM. Use the four-stage funnel to investigate a specific step. Compare segment definitions before interpreting a gap. The current sample cannot establish the root cause. Interview shoppers about the last unexpected fee, inspect latency and failed payments, then decide whether the proposed experiment merits traffic.

**Design** — assign eligible visitors once to current or upfront shipping. Exclude test traffic using a rule fixed before analysis. Primary metric is checkout starts per eligible cart visitor. Secondary metrics are completed purchases, revenue per visitor and refunds. Establish the duration and stopping rule before launch. If assignment is inconsistent, review logging and resets before interpreting the effect.

**Events to define before a real pilot** — product_viewed, cart_added, shipping_estimate_seen, checkout_started, purchase_completed and refund_recorded. Use an anonymous session identifier, experiment arm, device, timestamp and deduplication key. Avoid personally identifying fields.

## Recording evidence

Use examples/interviews.csv and examples/pilot.csv. Start with a consent explanation, allow withdrawal, and use participant codes. Separate observed behaviour from opinions. Keep raw research private. Do not treat targets, synthetic tests, assumed rescue rates, feature scores or app screenshots as measured impact. For any live claim record the dates, numerator, denominator, inclusion rules and the version tested.
