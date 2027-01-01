# CareSignal product requirements

**Portfolio reconstruction · HiLabs APM case · Saumyadeep Gain**

This design uses five fictional profiles. Its administrative workflow is a prototype. No real staff receive requests. It offers no medical guidance and makes no treatment decisions.

## User problem

An assigned nurse must reconcile records across several tools before speaking with a member. A new request can arrive while ownership is changing. A member needs to see whether anyone received a callback request without being required to repeat the issue.

**Product hypothesis.** Showing a source, timestamp, verification state and accountable owner for every open item will reduce time spent reconstructing histories while preserving safe contact.

## First release

| Priority | Capability | Acceptance test |
| --- | --- | --- |
| P0 | Source history | The nurse can distinguish event time from receipt time and identify every unresolved source conflict. A fresh entry never silently overwrites an existing fact. |
| P0 | Identity, consent and proxy | Block sensitive content and outbound contact when verification is missing. An expired proxy remains excluded after direct member access is restored. |
| P0 | Member access | A verified member can request human follow-up. Repeated requests are deduplicated. A new request after closure reopens a tracked item. |
| P0 | Ownership | An offered transfer retains the current owner. Acceptance changes ownership exactly once. Timeout records a fictional alert against the current owner. Real backup procedures remain a future requirement. |
| P0 | Closure | A nurse must check evidence, address open requests and sign a note. A timestamped audit trail identifies the actor and transition. |
| P1 | Alternative channels | Provide equivalent support through staffed voice and accessible text where consent permits. Offer interpreter support. A member can withdraw permission. |
| P1 | Reminder loop | Use only verified instructions. Record acknowledgements as self-reports and retain a direct route to staff. |
| Later | Scheduling integrations | Evaluate after identity handling, role restrictions, reliability and clinical review pass. |

## Workflow rules

1. Ingest eligibility and identity, admission or discharge events, clinical records, pharmacy records, claims, authorisations, bookings, access surveys and prior contact history. Keep the source, event time, receipt time and verification status.
2. Quarantine uncertain matches for authorised review. Retain conflicting evidence. Limit each view to the minimum needed information.
3. Assign a named nurse. Approved human staff define urgency rules and escalation coverage. Their operating procedures must cover urgent events, outages and unanswered handoffs.
4. Check contact permissions and allow a human request. Accept a handoff only when the recipient is eligible and has capacity. A pending transfer never clears the original owner.
5. Record the outcome, review the source-linked draft and sign the note. A subsequent request enters the queue with an owner.

## What this prototype exercises

| Profile | Try | Expected result |
| --- | --- | --- |
| A01 | Check the source, offer a handoff, then simulate timeout. | The assigned nurse retains the case. The event appears in the activity log. |
| A02 | Request a callback as the member. Return to the nurse view and verify the source. | Sign-off remains unavailable until the callback is completed. |
| A03 | Open the member view before identity verification. | Details and callback actions remain restricted. |
| A04 | Confirm the voice channel. | Only the verified voice route becomes available. |
| A05 | Restore member-only access, then transfer the case. | No proxy permission is granted. A receiving nurse must accept the transfer. |

The browser demo simulates a successful verification with one button and permits offers to named fictional team roles. The clock starts at 08:00, crosses an illustrative shift boundary at 08:30, and expires offers at 15 simulated minutes; these values are arbitrary fixture settings, not clinical or service thresholds. A timed offer never removes the current owner before accepted transfer. A consent withdrawal retains the outstanding request while blocking contact completion. Acknowledgement retains an overdue indicator. Closure requires a reviewed note, no pending transfer or callback and acknowledged review alerts. It stores events in memory only. Deployment would require independent authentication, secure persistent logs, conflict handling for simultaneous actions, roster checks, real timeout processing, access testing and clinical approval. No live reminders, record integrations, free-text inputs or AI engine are enabled.

## Proposed 90-day pilot

- **Days 1–15.** Shadow a team of 10–12 nurses and document the current process. Establish eligible cases, an anonymised comparison group where feasible, and a baseline by channel and case type.
- **Days 16–45.** Release the workbench to a subset of staff. Review every verification hold, routing timeout, complaint and overdue request. Keep an assigned owner and a manual fallback during outages.
- **Days 46–90.** Expand only after safety review. Compare changes from baseline with any comparison group. Investigate differences by channel and case mix. Report sample sizes and uncertainty.

| Question | Metric | Safeguard |
| --- | --- | --- |
| Is time released? | Median preparation and documentation minutes per completed case | Check member-facing minutes separately. |
| Are transfers accepted? | Accepted offers divided by all offers, plus median time to acceptance | Count timeouts, reroutes and items without owners. |
| Are members heard? | Eligible requests completed within an agreed response window divided by all eligible requests | Review unresolved items and closure by channel. |
| Is access safe? | Count wrong-recipient incidents, unauthorised access and lost alerts | Pause affected workflows and investigate any event. |

The capacity calculator estimates hours as nurses × shifts × minutes saved per shift ÷ 60. It does not measure savings. Compare observed additional capacity with implementation, integration, training, language access, operations and security costs before scaling.

## Decision

Expand only if staff can demonstrate shorter preparation time, no unresolved safety issues and no material decline in service by channel. Agree thresholds and a response protocol with operations and clinical leads before enrolment. Keep clinical judgments and final actions with qualified staff throughout.

## Synthetic evaluation

See [CareSignal usability protocol](CareSignal-Usability-Protocol.md). Three built-in tasks score accepted state transitions independently of clicks; an optional result export contains no free text or names. Automated tests exercise deterministic fictional scenarios only, not human usability performance.
