# Service level objectives

Nine objectives are defined in [`slo/slos.py`](../slo/slos.py); four are
headline, one per family. This page says, for each of the four, what is
counted, where, the objective, and why we kept it or changed it. The reasons
for the two changes are argued in
[ADR 0001](adr/0001-slo-objectives.md).

Every figure below was measured on our own lab on **2026-12-21, from
21:49:50 to 22:00:50 UTC** (11 minutes), at degradation level 1 with every
fault switch off, unless a line says otherwise. The lab had started at
21:46:56 UTC. One business day lasts 60 seconds in the lab.

## Traffic measured on our lab

| What | Measured in 11 minutes | Rate |
|---|---|---|
| Complaints received by the gateway | 1,294 | **1.96 a second** (118 a minute) |
| LLM triage attempts | 1,295 | 1.96 a second: one attempt per complaint, no retry was needed |
| Complaints routed to a team | all of them | 95% within 1.32 s of arriving |
| Complaints a team sent back | 23 | 2.1 a minute |
| Reply drafts written by the LLM | 1,267 | half within 0.63 s, 95% within 1.11 s |
| Legal deadlines reached (payment products) | 147, after the 11 minutes | see the note |
| LLM cost | $0.111 triage, $0.092 drafts | $0.018 a minute |

Note on deadlines: a deadline arrives 15 business days after its complaint,
so none fell in the 11 minutes. The figure is the count at 22:04:41 UTC,
for complaints received at level 1 from 21:47 on; level 2 was switched on
at 22:00:58, so it is not a pure level-1 measurement. All 147 were met (0
breached).

In 30 days at this rate the platform receives 1.96 × 2,592,000 seconds =
**5.08 million complaints**. Every budget below starts from that number.

## Infrastructure: is it up and fast?

`triaged-in-time`

- **SLI (good events / total events):** complaints routed to a queue within
  60 seconds of arriving / complaints received.
- **Where it is counted:** the total at the gateway, where a complaint
  starts (`http_requests_total`, route `/complaints`); the good ones by
  triage when it finishes (`complaint_triage_seconds`, bucket 60 s). Counted
  at the start on purpose: a complaint that never leaves triage would never
  appear in a count kept at the end.
- **Objective and window:** **99.9%** over 30 days.
- **Kept or changed, and why:** **changed from 99%.** When the LLM provider
  cannot be reached, triage marks the complaint `triage_failed` and never
  queues it again (`lab/triage.py`): a bad event here can be a complaint
  nobody will read, while its legal clock runs. At 99% a total outage of
  the provider takes 8 minutes 38 seconds to reach the fast page's
  threshold, by when about 1,000 complaints are stranded; at 99.9% it takes
  52 seconds. Normal operation missed none of 1,294. The price: on a lab
  only minutes old the alert fires with no fault on (see the last section).

## Input validity: is what reaches and leaves the model in the expected shape?

`valid-triage`

- **SLI (good events / total events):** LLM triage attempts that return a
  complete, valid answer / LLM triage attempts.
- **Where it is counted:** in triage, on every attempt, when the answer is
  checked against the expected fields and the prompt's list of products
  (`triage_attempts_total`, by `result`).
- **Objective and window:** **99%** over 30 days.
- **Kept or changed, and why:** **kept.** It is counted per attempt, not per
  complaint: triage retries, and a complaint whose attempts all fail goes
  to a person, so an invalid answer costs a second paid call and no
  customer. One in a hundred is a fair price for that; a tighter objective
  would wake someone for a failure the retries already absorb. Measured: 0
  invalid of 1,295. The case that must page is a release that breaks the
  answer's shape; the rehearsal in
  [`runbooks/triage-v2.md`](runbooks/triage-v2.md) measures how fast it
  does.

## Output quality: is what comes out still right?

`reached-a-team`

- **SLI (good events / total events):** triaged complaints whose product
  leads to one of the six teams / triaged complaints (routed, routed by the
  keyword rules, or left unassigned).
- **Where it is counted:** in triage, the moment the answer is given
  (`triage_outcomes_total`, by `outcome`).
- **Known at once, or later? And what the other kind of signal would
  catch:** **at once**, with no human verdict: a product either leads to a
  team in the routing table or does not. It cannot see a complaint sent to
  a real team that is the wrong one. That is known **later**, half a
  business day to two days after triage, when the team opens the complaint
  and sends it back: the secondary objective `routed-right` (98%) counts
  those. During the measurement teams sent back 23 of 1,295 (1.8%), none of
  which `reached-a-team` could have counted.
- **Objective and window:** **99.9%** over 30 days.
- **Kept or changed, and why:** **kept.** Normal operation leaves none
  unassigned (0 measured), so any rise means the model's list of products
  and the routing table no longer agree: a release gone wrong, worth a
  page. An unassigned complaint is not lost, it waits at the dispatch desk,
  which is why 99.9% and not more.

## Business outcome: is the business getting what the AI is for?

`answered-in-time`

- **SLI (good events / total events):** payment-product complaints answered
  by their deadline / payment-product complaints whose deadline arrived.
  The deadline is 15 business days (Directive (EU) 2015/2366, Article 101).
- **Where it is counted:** when each deadline arrives, by the simulated
  world (`complaint_deadlines_total`, `psd2="yes"`, in `lab/world.py`): met
  if the complaint is answered by then, breached if not.
- **Objective and window:** **98%** over 30 days. Ticket only, never a page.
- **Kept or changed, and why:** **changed from 96%.** Each bad event is one
  customer the law says we failed. The template measured about 1% of
  misses in normal operation (0.98% on 2026-11-09, not our measurement; ours
  so far is 0 of 147). At 96% the ticket opened only when four times the
  normal number were late; at 98% it opens at twice. It never pages: when a
  deadline is missed it is too late to act on it, and the cause has its
  own alerts. (One cause paged too late on 2026-12-22, a provider refusing
  part of the calls:
  [ADR 0001](adr/0001-slo-objectives.md), last section.)

## One error budget, in events per 30 days

`triaged-in-time`, at 99.9%:

    complaints in 30 days = 1,294 / 660 s × 2,592,000 s = 5,081,891
    error budget          = 5,081,891 × (1 − 0.999)      = 5,082 complaints

5,082 complaints may be routed late, or not at all, in 30 days. A total
outage of triage spends that in 43 minutes (5,082 / 118 a minute). At the
former 99% the budget was 50,819 complaints: more than seven hours of
total outage.

## What pages, and what opens a ticket

`slo/build.py` gives every objective the same three alerts; each needs both
of its windows over the threshold.

| Alert | Burn rate | Windows | Budget spent when it fires | Result |
|---|---|---|---|---|
| `SLOBurn14_4x` | 14.4 | 1 hour and 5 minutes | 2% in one hour | **page** |
| `SLOBurn6x` | 6 | 6 hours and 30 minutes | 5% in six hours | **page** |
| `SLOBurn1x` | 1 | 3 days and 6 hours | 10% in three days | ticket |

| Objective | Pages | Ticket |
|---|---|---|
| `triaged-in-time`, `valid-triage`, `reached-a-team` | 14.4× and 6× | 1× |
| `routed-right`, `gateway-available`, `drafts-fast`, `report-on-time`, `desk-queue-short` | 14.4× and 6× | 1× |
| `answered-in-time` | never | 1× |

That is 25 alerts for 9 objectives. Who receives a page and what they do
first is in the [on-call charter](on-call-charter.md).

**Do not read these alerts on a lab younger than 70 minutes.** A burn rate
over one hour has less than one hour of data, and a few events weigh as
much as thousands. With no fault on, our lab fired the two page alerts of
`triaged-in-time` several times between 21:48 and 21:53 UTC, and its
ticket on and off until 22:00: the complaints in flight between the gateway
and triage count as not yet routed, and at 99.9% two or three of them are
enough when the window holds only a few hundred. Every rehearsal in
[`runbooks/`](runbooks/README.md) starts on a lab at least 70 minutes old
for that reason.
