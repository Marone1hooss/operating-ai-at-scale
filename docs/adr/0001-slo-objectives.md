# 0001: Tighten triaged-in-time to 99.9% and answered-in-time to 98%; keep the other two headline objectives

- **Status:** accepted; reviewed on 2026-12-22 after the rehearsals (last section), decision unchanged
- **Date:** 2026-12-21
- **Author:** Marouane Housni
- **Lesson:** L01

## Context

The lab ships with the lecture's four headline objectives. They are a
starting point: each had to be kept or changed with a reason.

What we measured on our lab, on 2026-12-21, 21:49:50 to 22:00:50 UTC (11
minutes, level 1, every fault switch off, lab started at 21:46:56 UTC):

| | Measured |
|---|---|
| Complaints received | 1,294 in 11 minutes: **1.96 a second** |
| Routed within 60 seconds | all of them; 95% within 1.32 s |
| LLM triage attempts returning an invalid answer | 0 of 1,295 |
| Complaints reaching no team | 0 |
| Complaints a team sent back as not theirs | 23 of 1,295: 1.8% |

Three facts about the platform, read in its code, weigh on the choice:

- **A complaint triage gives up on is never queued again.** When the LLM
  provider cannot be reached, triage marks the complaint `triage_failed`
  and stops (`lab/triage.py`). No team and no desk sees it, and its legal
  clock keeps running. `triaged-in-time` is the only headline objective
  that counts it: it is measured from the gateway, where complaints start.
- **An invalid LLM answer loses nothing by itself:** triage retries, and a
  complaint whose every attempt fails goes to a person.
- **`answered-in-time` is the law's own measure**: a payment-services
  complaint answered within 15 business days. It lags its cause by 15
  business days (15 minutes in the lab), so it never pages.

## Options considered

| Objective | Option | For | Against |
|---|---|---|---|
| `triaged-in-time` | keep 99% | fewer alerts; the lecture's value | allows 50,819 complaints in 30 days to be late or lost before the budget is spent; the fast page needs 14.4% of an hour's complaints to be bad, which a **total** outage of the provider reaches only after 8 minutes 38 seconds |
| | **99.9%** | budget of 5,082 complaints; the same total outage reaches the fast page's threshold in 52 seconds; normal operation misses none | ten times more sensitive to noise: on a lab a few minutes old the alert fires with no fault (below) |
| | 99.99% | tighter still | a budget of 508 complaints in 30 days is spent by four minutes of provider outage: every incident would freeze releases for the month |
| `valid-triage` | **keep 99%** | a bad attempt costs money and no complaint; a ticket is the right answer to a slow rise | a provider that degrades by 0.5% goes unseen for days |
| | 99.9% | pages on small rises | wakes someone for a failure that retries already absorb |
| `reached-a-team` | **keep 99.9%** | known the moment triage answers; zero in normal operation, so any rise is a release gone wrong | none found |
| `answered-in-time` | keep 96% | room for the law's exception (a holding reply, up to 35 days) | the three-day ticket opens only when four times the normal number of customers are answered late |
| | **98%** | normal operation misses about 1% (the template's measurement of 2026-11-09), so the ticket opens at twice normal | half the budget is spent in a normal month: less room for a bad week |
| | 99% or more | nearest to what the law asks, which is all of them | at or under the normal miss rate: the ticket would never close |

## Criteria

1. **Does the failure we fear most page?** For us: complaints that nobody
   will ever read. Only `triaged-in-time` sees them, and at 99% it tolerates
   one in a hundred.
2. **Does normal operation leave budget to spend?** An objective at the
   normal error rate is a permanent alert.
3. **What does one unit of budget cost a customer?** A late draft costs an
   agent a few seconds. A complaint answered late is one person the law
   says we failed.
4. **Who is woken, and can they act?** Nobody is paged for a deadline
   missed today because of something that happened three weeks ago.

| | Criterion 1 | Criterion 2 | Criterion 3 |
|---|---|---|---|
| `triaged-in-time` 99% to **99.9%** | pages 10 times sooner on the same failure | measured misses: 0 of 1,294 | a missed complaint may be lost, not late |
| `valid-triage` kept at 99% | no complaint is lost | measured: 0 invalid of 1,295 | money only |
| `reached-a-team` kept at 99.9% | already pages within minutes | measured: 0 | an unassigned complaint waits at the desk |
| `answered-in-time` 96% to **98%** | never pages, by design (criterion 4) | about half the budget in a normal month | a breach of the law per unit |

## Decision

`triaged-in-time` moves from 99% to **99.9%**; `answered-in-time` from 96%
to **98%**, still ticket only. `valid-triage` stays at 99% and
`reached-a-team` at 99.9%. The five secondary objectives are unchanged.
`slo/slos.py` says the same, and `docs/slos.md` gives the arithmetic.

## Consequences

**Easier.** A provider outage is paged while the damage is still dozens of
complaints, not thousands. The compliance ticket opens at twice the normal
number of late answers instead of four times.

**Harder, and measured.** `triaged-in-time` divides a counter kept by
triage by a counter kept by the gateway, so the two or three complaints in
flight at any instant count as "not yet triaged". Over a full window that
cancels out. On a lab that has just started it does not: with no fault on,
our lab fired the page alerts for `triaged-in-time` several times between
21:48 and 21:53 UTC, and the ticket on and off until 22:00, 13 minutes
after its start. At 99% the same artefact is ten times further from the
threshold. We accept it: **no alert is read on a lab younger than 70
minutes**, which the rehearsals need anyway, and a production platform is
never a few minutes old.

**To watch.**
- The first rehearsal of
  [`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md) must show
  the page arriving as fast as the arithmetic says. If it does not, this
  record is reopened.
- `routed-right` spent 0.89 of its budget rate during the measurement (1.8%
  sent back against 2% allowed, on 23 events). It is a secondary objective
  and we left it; eleven minutes is too short to move it either way.
- `answered-in-time` at 98%: if a normal month spends more than the budget,
  the objective was set on one measurement of 0.98% that we did not make
  ourselves, and has to be measured again over a longer run.

## Reviewed on 2026-12-22, after the rehearsals

The first item of *To watch* asked the first rehearsal to show the page
arriving as fast as the arithmetic says. It did, and it also showed a case
the arithmetic had not looked at.

| | Computed in this record | Measured on 2026-12-22 |
|---|---|---|
| Provider unreachable (every complaint fails or waits) | fast page's threshold reached in 52 seconds | slow page 58 s after the stop command, fast page 1 min 13 s ([chaos 001](../chaos/001-provider-unreachable.md)) |
| Provider refusing 30% of calls (2.2% of complaints fail) | not computed | ticket after 2 to 6 minutes; slow page after 17 and 30 minutes on two labs; **no fast page** in 19 and 32 minutes ([`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md)) |

At 99.9%, a failure of 2.2% is a burn rate of 22: well above the fast
page's 14.4. The page still does not come, because it also needs 1.44% of
a whole hour's complaints to have failed, which at 2.2% takes about 39
minutes. At the former 99% the same failure would be a burn rate of 2.2
and would never page at all: the tighter objective is what made this
failure visible, as a ticket, within minutes.

**The decision stands.** What the review adds is outside the objective:
complaints that triage gives up on are not late, they are lost until
someone requeues them, and a burn-rate alert is the wrong tool for a loss
that small and that final. The
[post-mortem of 2026-12-22](../postmortems/2026-12-22-provider-overload.md)
carries the two actions: triage retries by itself, and a page on stranded
complaints. Until then the ticket on `triaged-in-time` is delivered like a
page ([on-call charter](../on-call-charter.md)).

The third item, `answered-in-time` at 98%: over the 20 quiet minutes
before each of four runs that night, payment deadlines were missed at
1.0%, 0.9%, 1.3% and 1.4% (12 of 1,185; 11 of 1,191; 16 of 1,207; 17 of
1,193). Normal operation spends half to two thirds of that budget. The
objective holds; a longer quiet run is still owed.
