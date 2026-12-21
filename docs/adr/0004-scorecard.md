# 0004: Retire the level-3 scorecard; when the main credit model is down, people decide

- **Status:** accepted
- **Date:** 2026-12-21
- **Author:** Marouane Housni
- **Lesson:** L04
- **Signed by:** the credit product owner, accountable for a retirement
  ([`raci.md`](../operating-model/raci.md), row *retirement*). Carried out by
  the credit model owner and the platform engineer; the AI risk and
  governance lead is consulted on what must be kept.

## Context

The credit platform has two models. `gbm-2026.11.0` decides. At degradation
level 3, `scorecard-2026.11.0`, a logistic regression trained in the same
run, decides instead. Our [inventory](../operating-model/inventory.md) found
it with no owner; our
[quarterly review](../operating-model/reviews/2026-12-21-quarterly.md)
carded it for the first time. What we know, all from the credit lab (labs
repository commit `4004141`) on 2026-12-21:

- **It is as accurate as `gbm`:** AUC 0.782 against 0.787, out of fold, on
  the 1,000 applications (`python -m lab.card --model scorecard`, 21:04 UTC).
- **It decides differently for 215 applicants in 1,000.** Where only one
  model would approve, about a third of the applicants did not repay,
  whichever model it was (18 of 57, and 22 of 69, on out-of-fold scores).
  Neither is right more often; they are right about different people.
- **It quotes sex and marital status in 126 refusals and referrals**, against
  55 for `gbm`.
- **It has decided, unseen.** In our level-3 drill (21:24:08 to 21:30:08
  UTC) it took 699 decisions; the approval rate stayed between 0.628 and
  0.665, in its band, and no alert started.
- **It is not an automatic fallback.** We switched the main model off at
  level 1 (`python -m lab.faults on scorer-down`, 21:47:06 UTC) and did
  nothing for four minutes: **453 applications ended in `error`**, with no
  decision, no letter and no audit record. The ticket on `decisions-in-time`
  started after 45 seconds and the first page after 3 minutes 15 seconds
  (lab 44 minutes old, so earlier than on a lab that has run for hours).
  Nothing moves the platform to level 3 by itself: a person has to. The
  scorecard only changes *which* level that person switches to.
- **Level 4 works.** Switched on at 21:51:06 UTC, it sent every application
  to manual review, 367 in 3 minutes 15 seconds (about 115 a minute, the
  lab's whole traffic), and the errors stopped. Back at level 1 at 21:54:21,
  decisions resumed within 15 seconds.

[ADR 0003](0003-sensitive-attributes.md) retrains both models without age
and the sex-and-status answer. Measured there: the retrained scorecard
quotes neither (126 to 0), keeps its accuracy (AUC 0.780) and still differs
from the retrained `gbm` for 221 applicants in 1,000.

## Options considered

| Option | For | Against |
|---|---|---|
| **A. Keep it as it is** | no work | a model that decides about people with no owner, no card and no review, quoting sex and marital status in a third of its refusals. The one option the review rules out |
| **B. Retrain it and keep level 3** (with ADR 0003, an owner, a card, monthly tables by group) | applications keep being decided while `gbm` is down; the sex-and-status problem goes with ADR 0003 | every duty of a high-risk model, twice, for a model that runs a few minutes a year; and 221 applicants in 1,000 would still get a different decision depending on the hour they applied |
| **C. Retire it: with `gbm` down, every application goes to a person** | one model to own, card, monitor and explain; one answer to "which model decided my application?"; a person decides exactly when the automation is least trustworthy | an outage costs the manual-review desk its whole capacity: about 115 applications a minute in the lab; applicants wait longer |
| **D. Replace it with rules** (a short list of hand-written criteria at level 3) | simple to read and to explain | still a second decision-maker to own and justify, less accurate than either model, and written from nothing we have measured |

## Criteria

| Criterion | A. keep | B. retrain | **C. retire** | D. rules |
|---|---|---|---|---|
| Every model that decides has an owner and a card | no | yes, at twice the work | **yes: one model** | a rule set to own instead |
| The same applicant gets the same decision whatever the hour | no (215 of 1,000 differ) | no (221 of 1,000 differ) | **yes**: one model, or a person | no |
| Applications decided during an outage of `gbm` | automatically, once someone switches | automatically, once someone switches | **by people**, about 115 a minute in the lab | automatically, less well |
| Applications lost before anyone acts (453 in 4 minutes) | the same | the same | **the same**: no option changes it | the same |
| Letters quoting sex and marital status | 126 per 1,000 | 0 after ADR 0003 | **none from it** | depends on the rules |
| Obligations to meet by 2 December 2027 (gap analysis) | for two models, one undocumented | for two models | **for one** | for one model and one rule set |

The fourth row decided how we read the others. The scorecard is defended as
continuity, and in our run the harm of an outage happened **before** any
fallback: in the minutes between the failure and a person switching levels.
That time is the same whether the switch is to level 3 or to manual review.

## Decision

**Retire `scorecard-2026.11.0`.** The credit platform keeps three levels:
full service; no refusal without a person; every application to a person.
When `gbm` cannot answer, the engineer on call moves the platform to manual
review, and the credit product owner is told at once.

In practice, as a normal change
([`change-workflow.md`](../operating-model/change-workflow.md)):

1. **Before switching it off**, list who reads its output: the `decider`
   and the nightly re-scoring (`lab/batch.py`), and nothing else, checked
   in the code and in the audit trail's `model_version`.
2. Remove the level-3 branch from `lab/scorer.py`, stop training the model
   in `lab/train.py`, and renumber the levels in `lab/faults.py`
   ([`degradation.md`](../degradation.md) has the new table).
3. **Keep what the law requires:** the 699 decisions it took stay in the
   audit trail with their `model_version`, and its card stays in the
   quarterly review. Retiring the model does not retire its records.
4. Write the credit platform's runbook for "the main model is down": the
   alert (`decisions-in-time`), the switch to manual review, and what to do
   with the applications that ended in `error` before it.
5. The credit product owner sizes the manual-review desk for an outage, and
   states how long the platform may stay in manual review before
   applications are no longer accepted.

## Consequences

**Easier.**
- One credit model: one owner, one card, one set of tables by group, one
  impact assessment. The retraining of ADR 0003 is done once.
- The inventory loses a row instead of gaining an owner to find, and the
  nightly re-scoring can only ever read `gbm`: the jump to 1.7% of the book
  "at risk" that we saw during the drill cannot happen again.
- A refused applicant can be told which model decided, without a footnote
  about the hour.

**Harder.**
- **An outage of `gbm` now costs people's time, at once.** At the lab's two
  applications a second, thirty minutes of manual review is about 3,450
  applications for the desk. Norvane must decide what it does past the
  desk's capacity: queue them, or stop accepting them.
- **Manual review leaves no record in the audit trail today.** At level 4
  the `decider` hands the application over before anything is recorded
  (`lab/decider.py`): during our 3 minutes at level 4, `audit_records_total`
  did not move. A decision taken by a person is still a decision about a
  person; recording it is the first thing to build, and it is now on the
  path every outage takes.
- **The 453 applications that ended in `error` are nobody's.** No level
  catches them and no runbook exists for them yet. This decision does not
  fix that; it stops us believing the scorecard did.

**What would make us reverse it.** If `gbm` is unavailable for more than
thirty minutes in a quarter, or if manual review during an outage produces
decisions worse than a model would (the desk's overturn rate and the
default rate of what it approves, at the 30-day review), a fallback model is
built again: owned, carded and reviewed from its first day, which is what
the scorecard never was.

**To watch.**
- `decisions-in-time`: it is now the only signal that `gbm` is down.
- The number of applications ending in `error`, which no objective counts
  by itself today.
- The date on which the model is actually switched off: until then this is
  a decision, and the [maturity assessment](../operating-model/maturity.md)
  counts it as one.
