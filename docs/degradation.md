# Degradation hierarchy

*The four levels, from full service to everything at the dispatch desk. Every
loss is measured on our lab, with its date.*

| Level | What runs | What is lost (measured) | Go down to it when | Never use it for | Who decides | How long at most |
|---|---|---|---|---|---|---|
| 1 · Full service | | | | | | |
| 2 · Template drafts | | | | | | |
| 3 · Keyword rules | | | | | | |
| 4 · Everything to the desk | | | | | | |

## How we measured

*The commands, the date, how long each level ran, and what we read on the
dashboard.*

## The credit platform's levels, after ADR 0004

The table above is the complaint platform's. The credit platform has its own
hierarchy, run from the labs repository (`l03-governance`), and
[ADR 0004](adr/0004-scorecard.md) changes it: the level that handed every
decision to the scorecard is removed.

**Before** (`lab/faults.py` of the credit lab):

| Level | What runs |
|---|---|
| 1 | full service: `gbm` decides |
| 2 | no refusal sent automatically: every decline goes to a person |
| 3 | decisions from the scorecard, not the main model |
| 4 | no automated decision: every application goes to manual review |

**After:**

| Level | What runs | What is lost (measured) | Go down to it when | Never use it for | Who decides | How long at most |
|---|---|---|---|---|---|---|
| 1 · Full service | `gbm` decides: approve, refer, decline | nothing. About 115 decisions a minute, 64.6% approved, 16.5% referred to a person, 18.9% declined (2,586 decisions, 21:03 to 21:31 UTC) | | | | |
| 2 · No refusal without a person | `gbm` scores; a decline becomes a referral | the desk's time: the refusals it now reads are 18.9% of applications on top of the 16.5% already referred, so about twice its normal load. Measured under this rule during our level-3 drill: 35.5% of decisions referred | the refusals are in doubt: a form or data release under investigation, a by-group table outside its range, a complaint about reasons | an outage of `gbm`: it still needs the model | the engineer on call, alone; the credit product owner is told | one business day, then the product owner decides again |
| 3 · Every application to a person (was level 4) | no automated decision | every automatic decision: about 115 applications a minute go to manual review (367 in 3 minutes 15 seconds). **And the record:** nothing is written to the audit trail at this level (`audit_records_total` did not move) | `gbm` cannot answer (`decisions-in-time` pages), or its decisions cannot be trusted at all | saving time on a problem level 2 covers: it stops the automation for everyone | the engineer on call switches; **the credit product owner decides to stay** | 30 minutes without the product owner's decision |

**What disappears:** deciding with another model while `gbm` is down. It was
never automatic: in our run nothing moved the platform by itself, and 453
applications ended in `error` in the four minutes before a person switched
levels. That gap exists at every level and is the first thing the credit
platform's runbook has to cover.

### How we measured the credit platform

Credit lab, labs repository commit `4004141`, started 2026-12-21 at 21:03
UTC, sampled from Prometheus every 15 seconds.

| UTC | Command (`docker compose exec gateway python -m lab.faults ...`) | What we read |
|---|---|---|
| 21:24:08 to 21:30:08 | `level 3`, then `level 1` | 699 decisions by the scorecard, 0 declined, 35.5% referred; approval rate 0.628 to 0.665; no alert started |
| 21:47:06 | `on scorer-down`, at level 1 | all applications end in `error` within a minute, 453 in four minutes; ticket on `decisions-in-time` after 45 s, first page after 3 min 15 s |
| 21:51:06 to 21:54:21 | `level 4` | errors stop; 367 applications to manual review; no audit record written |
| 21:54:06, 21:54:21 | `off scorer-down`, `level 1` | decisions resume within 15 s |

The lab was 21 to 51 minutes old during these runs, so the alerts' long
windows were not full: the alert times are earlier than on a lab that has
run for hours. The shares at level 1 come from the audit trail
(`docs/operating-model/inventory.md` has the query and its output).
