# CareSignal · fictional usability protocol

**Status:** Self-administered prototype exercises, not human research, clinical workflow validation or a completed nurse pilot. No participant was contacted or recruited. Use only the supplied fictional examples. No patient details, health records, identifying information, actual messaging or clinical decisions.

## How to run the local exercise

1. Open CareSignal, expand **Run a timed usability test**, choose a task and read the consent notice. Start test opts into ephemeral timing and resets the fictional queue. Regular simulation is available without recording.
2. Complete the steps below without adding patient data. Stop or withdraw & erase at any time. The timer is wall-clock time, unrelated to the synthetic shift clock. An accepted workflow action is counted separately from elapsed time and from rejected transition attempts.
3. The task finishes only when ordered accepted state changes and the final expected outcome match. An optional 1–7 ease rating may be provided; downloads are manual. Reload removes the in-tab record. Withdrawal erases only the in-tab result, not files already downloaded by the user.

| Task | Scenario | Expected outcome |
|---|---|---|
| A03 | Inspect identity hold, simulate clearance, offer to support, accept as support, review and close | Support is the current owner and sole signatory; member access was restricted before review. |
| A01 | Review source, offer to support, simulate timeout, acknowledge expired-offer alert | Assigned nurse retains ownership. The expired offer and separate elapsed-review alert appear; acknowledgement cannot erase due status. |
| A04 | Verify voice consent, request a callback as member, withdraw, opt back in, complete as owner and review note | Request remains tracked throughout withdrawal, completion blocked until renewed permission, case closes without SMS or proxy grant. |

## Record definitions and interpretation

- `completed`: expected ordered state transitions and final state satisfied when the local task ended. It does not measure patient safety or clinical outcomes.
- `steps` / `totalSteps`: matching accepted transitions, not button presses. `actionAttempts` includes all reducer submissions; `rejectedAttempts` is the subset refused. Neither measures clinical error or actual worker productivity.
- `seconds`: elapsed browser performance-clock time, including pauses; this is not the simulation's clock or a staffing SLA.
- `ease`: optional ordinal self-rating from 1 (very difficult) to 7 (very easy). Null indicates missing. Do not average missing as zero.
- `evidenceType`: local self-administered fictional task, not a confirmed participant or nurse pilot. Automated tests use the same fixture but are reported separately as synthetic QA.

## Proposed evaluation before any external use

Only after the organisation approves recruitment, consent, privacy review and accessibility protocol: run a moderated fictional-only usability session, use the same tasks and note attempts, task completion, elapsed time, ease and observable navigation failures. Define the denominator as all started, non-withdrawn tasks; report stopped tasks separately from completions and disclose missing ratings. Report distributions, sample sizes and uncertainty, not guaranteed improvements, cost savings or safety outcomes. Real staff identities are unnecessary for this portfolio.

A real clinical product would additionally require approved identity/role enforcement, secure persistent and audited event handling, concurrency controls, real roster verification, outage paths, approved communication consent, escalation coverage and local regulatory and clinical review. No actual workflow should depend on this prototype. All expiry and shift values are arbitrary exercise parameters.
