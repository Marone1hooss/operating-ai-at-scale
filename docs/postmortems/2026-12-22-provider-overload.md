# Post-mortem: an overloaded provider, a runbook that made it worse

**Incident of 2026-12-22, 01:09 to 02:41 UTC, complaint platform.**
Blameless: this page describes what the system and its documents let
happen. Roles are named, never people. Written by the incident owner, the
platform engineer on call.

**Why a post-mortem.** Legal deadlines were missed because of the platform:
the second trigger of the [on-call charter](../on-call-charter.md). No
objective spent 20% of its budget (*Impact*).

**How the incident was run.** On our lab, at commit `3696578`, started at
23:52:19 UTC the day before (77 minutes old at the first fault). Two fault
switches were turned on, five minutes apart, and the engineer on call was
played by a script that follows the runbook as it was written that night,
with fixed human delays (two minutes to acknowledge a page). In the lab
**one business day lasts 60 seconds**: a complaint's 15-day deadline is 15
minutes after it arrives, and the desk's and the teams' work is on that
clock too. The alerts' windows are not compressed: a page that takes 17
minutes costs the lab's customers 17 business days. On a real platform the
same page would cost 17 minutes; the order of events and the mechanisms
below would be the same, the share of deadlines lost would not.

## Summary

The LLM provider started refusing 30% of calls. Triage gave up on 1 to 5
complaints a minute and left each of them in no queue. Nobody was paged
for 16 minutes 49 seconds: the burn rate was 33, but the fast page needs
an hour's worth of evidence. By then the first stranded complaints had
already missed their deadline. The engineer followed the runbook and
switched triage to the keyword rules (level 3). The rules sent 35% of
complaints to the wrong team; the dispatch desk, which was at half staff
that morning without the platform having any way to know it, received 43
complaints a minute and re-routed 7. Its queue reached 575 and took until
02:41 to empty. **429 payment-product complaints missed their legal
deadline, against 29 at the normal rate; 392 of them arrived during the
15 minutes at level 3.** The provider's failure by itself would have cost
about 20.

## Impact

| What | Figure | Evidence |
|---|---|---|
| Complaints stranded at `triage_failed` | **69**, between 01:09:28 and 01:28:10 | Loki: `sum(count_over_time({service_name="triage"} \|= "triage failed" [30m]))` at 01:39 gives 69; `lab.retriage` printed `69 complaints at triage_failed` at 01:28:17 |
| ...of which already past their deadline when requeued | 21 | the 21 log lines older than 01:13:54 (requeue at 01:28:54, less 15 minutes) |
| Complaints routed by the rules | 1,848 in 14 min 59 s | Loki: `sum by (outcome) (count_over_time({service_name="triage"} \|= "complaint routed" [899s]))` at 01:43:17; Prometheus `increase(triage_outcomes_total{outcome="rules"}[899s])`: 1,845 |
| ...sent back by the team that opened them | 646 (35%) | `sum(increase(routing_sent_back_total[899s]))` at 01:43:17; Loki counts 643 lines `complaint sent back` |
| Desk queue | 0 until 01:29; above 50 from 01:30:30; **575 at 01:45:00**; 0 at 02:40:45 | `max(dispatch_queue_depth)` |
| **Payment-product deadlines missed, complaints received 01:09:17 to 01:28:18** (provider refusing, level 1) | **37 of 1,147 (3.2%)** | `sum by (psd2, result) (increase(complaint_deadlines_total[1141s]))` at 01:43:18 |
| **Payment-product deadlines missed, complaints received 01:28:18 to 01:43:17** (level 3) | **392 of 910 (43.0%)** | the same query over `[899s]` at 01:58:17 |
| The same, the 20 minutes before the incident | 17 of 1,193 (1.4%) | the same query over `[1200s]` at 01:04:00 |
| The same, complaints received after the return to level 1 | 7 of 505 (1.4%) | the same query over `[583s]` at 02:08:00 |
| Other products' deadlines (no legal limit of 15 days) | 275 of 869 missed at level 3 | the same queries, `psd2="no"` |
| Drafts from the template | 46 during the refusals, all 1,307 at level 3 | `sum by (source) (increase(drafts_total[...]))` |

At the normal 1.4%, 29 of these 2,057 payment complaints would have been
late: **about 400 customers were answered late because of the incident**,
about 20 through the stranded complaints and about 380 through level 3.

**Error budgets (30 days):**

| Objective | Bad events in the incident | 30-day budget | Share |
|---|---|---|---|
| `triaged-in-time` (99.9%) | 69 complaints not routed within 60 s | 5,082 | 1.4% |
| `routed-right` (98%) | 711 complaints sent back | 101,638 (2% of 5,081,891) | 0.7% |
| `answered-in-time` (98%) | 429 deadlines missed | 51,538 (2% of 59.65 payment deadlines a minute) | 0.8% |
| `desk-queue-short` (99%) | 70 minutes counted bad: more than 50 waiting from 01:30:30 to 02:35:30, and the rule looks back five minutes (`(1 - avg_over_time(slo:desk_queue_short[75m])) * 75` at 02:43) | 432 minutes | 16.2% |

Three budgets say this was a small incident and the fourth, the desk's,
stays under the charter's 20%. The 400 customers say it was not small: an
objective counted over 30 days does not see 15 bad minutes. That is why
the charter's second trigger exists.

## Timeline (UTC, 2026-12-22)

| Time | What happened | Evidence |
|---|---|---|
| 01:04:11 | The dispatch desk is at half staff. Nobody on the platform side knows: it is not a metric | fault log: `lab.faults on dispatch-short`; later visible as `rate(dispatch_rerouted_total)` at 5.5 a minute instead of 12 |
| 01:09:17 | The provider starts refusing 30% of calls | `sum by (service, outcome) (rate(llm_requests_total[1m]))`: `http_529` appears for triage and the drafter |
| 01:09:28 | First complaint given up on | log line `triage failed`, `exception_type="OverloadedError"`, complaint `ff8029c5076440e28c1fc9c21c6ca8c5`, trace `efc738110d12a30fb74ec8147f5f6c72` |
| 01:11:39 | Ticket on `triaged-in-time`. Tickets are read the next business day | alert `SLOBurn1x`; burn rate over 5 minutes 29 at 01:12, 44 at 01:16 (`slo:error_ratio{slo="triaged-in-time",window="5m"} / 0.001`) |
| 01:24:26 | The first stranded complaint reaches its deadline, unanswered. **No page yet** | received 01:09:26.385 (log line `complaint received`, same trace) plus 15 minutes |
| 01:26:06 | **Slow page** on `triaged-in-time`, 16 min 49 s after the cause. 62 complaints stranded. It fires eight times in seven minutes, stopping in between | alert `SLOBurn6x`; at 01:26:06 `slo:error_ratio{slo="triaged-in-time"}` is 1.98% over `30m` and 0.62% over `6h`, both just over the 0.6% the slow page needs. The fast page (`SLOBurn14_4x`) never fires: over `1h` the ratio is 1.02%, and it needs 1.44% |
| 01:28:10 | Page acknowledged. First check of the runbook: the provider, not us | `lab.faults list`: `[ON ] llm-overloaded` |
| 01:28:17 | First check: `69 complaints at triage_failed` | `python -m lab.retriage` |
| 01:28:18 | **Level 3**, as the runbook says. The desk lead is to be told; the runbook does not say to ask | `max(degradation_level)` = 3 |
| 01:28:54 | The 69 are requeued and routed by the rules; 0 left at 01:29:28 | `lab.retriage requeue`; trace `efc738110d12a30fb74ec8147f5f6c72`: span `queue wait` of 1,167.7 s, then `triage.outcome = rules` |
| 01:30 | Teams start sending back what the rules routed: 35 a minute at 01:30, 64 at 01:31 | `sum(rate(routing_sent_back_total[1m])) * 60` |
| 01:30:30 | Desk queue above 50. **The panel *Desk backlog* shows 13 minutes of desk work, 16 at 01:30:45**: more than the days a complaint has. It stays orange; nobody is asked to look | `max(dispatch_queue_depth) / clamp_min(sum(rate(dispatch_rerouted_total[5m])) * 60, 1)` |
| 01:31:09, 01:31:39 | Tickets on `routed-right` and `desk-queue-short` | alerts `SLOBurn1x` |
| 01:37:07 | **Page** on `desk-queue-short`, 8 min 49 s after level 3. Queue 309, 51 minutes of desk work. The desk lead is told, and says the desk is at half staff | alert `SLOBurn6x`; fast page at 01:39:24 |
| 01:40:11 | The desk is back at full staff | fault log; `rate(dispatch_rerouted_total)` back to 12 a minute at 01:44 |
| 01:42:15 | The provider recovers | `http_529` gone from `llm_requests_total` |
| 01:43:17 | Level 1, 14 min 59 s after level 3 | `max(degradation_level)` = 1 |
| 01:44 to 01:59 | The deadlines of level 3's complaints arrive: 24 to 36 payment deadlines missed a minute. Ticket on `answered-in-time` at 01:44:37 | `sum(rate(complaint_deadlines_total{psd2="yes",result="breached"}[1m])) * 60` |
| 01:45:00 | Desk queue peaks at 575 | `max(dispatch_queue_depth)` |
| 01:48:26 | Check: 0 complaints stranded | `python -m lab.retriage` |
| 02:00 | Missed deadlines back to the normal rate (0 to 1 a minute) | the same query |
| 02:40:45 | Desk queue at 0. End of the incident | `max(dispatch_queue_depth)` |

**Two complaints, followed in their traces** (Grafana, Explore, Tempo, the
trace id):

- `efc738110d12a30fb74ec8147f5f6c72`, a stranded complaint. Received
  01:09:26. Span `messages.create` in error after 2.4 s (three tries).
  Then **one span `queue wait` of 1,167.7 seconds**: 19 business days in
  no queue. Routed by the rules at 01:28:54, opened at 01:30:33, answered
  at 01:36:13, `within_deadline = no`.
- `95f2461d94576dcf1040db4b6587dcbf`, a complaint the rules misrouted.
  Received 01:30:10, routed to `collections` in 5 ms. Span `agent opens
  complaint` (`team = collections`) at 01:31:01: not theirs, sent back.
  **Then nothing for 11 minutes 59 seconds**: the desk's queue, which
  leaves no span. Opened by `loans` at 01:43:00, answered at 01:46:28,
  `within_deadline = no`.

## Contributing causes

No single cause: each of these was needed.

1. **Triage never retries a complaint whose LLM call failed.** It marks it
   `triage_failed` and moves on (`lab/triage.py`). A 30% refusal rate
   becomes 2% of complaints lost, quietly.
2. **The paging policy is slow on a partial failure.** At 3% of complaints
   failing the burn rate is over 30, but the fast page also needs 1.44% of
   a full hour, and the slow page 0.6% of six hours. The ticket came after
   2 minutes and is read the next day.
3. **Nothing counts stranded complaints as such.** The engineer learned
   the number (69) from a command run after the page.
4. **The runbook sent triage to level 3 as its first step**, for any
   provider failure. Level 3 had been measured for its routing (35% sent
   back) and never for its deadlines: the laptop slept before they arrived
   ([`degradation.md`](../degradation.md), *What this measurement does not
   cover*). The runbook treated an unmeasured level as safe.
5. **The desk was at half staff and the platform did not know.** The
   charter says the desk's staffing "is the desk lead's, not ours"; level 3
   makes it ours within two minutes.
6. **The engineer could decide level 3 alone**, and the desk lead was to be
   *told*. The one person who knew the desk could not absorb it was not
   asked.
7. **The signal that level 3 was failing was on the dashboard and tied to
   nothing.** *Desk backlog* passed 15 minutes at 01:30:45; its orange
   threshold was 15 and its red 60, chosen before we knew what a minute at
   the desk costs. The page came 6 minutes 22 seconds later.

## What went well

- The requeue worked: 69 complaints put back in one command, 0 left 34
  seconds later, and again 0 nineteen minutes later.
- Every stranded complaint had its trace: 69 trace ids from the log lines,
  69 found in Tempo, 12 or 13 spans each. The trace context is stored with
  the complaint, so the requeue 19 minutes later continued the same trace.
- The log line `triage failed` carries the complaint id, the trace id and
  the exception type: the cause was read in one query.
- The runbook's first check (us or the provider, how many stranded) took
  seven seconds.
- The way back was clean: complaints received after 01:43:17 missed their
  deadline at the normal rate (7 of 505).

## What went wrong

- 16 minutes 49 seconds without a page while complaints were being lost.
- The first deadline was missed before the page.
- The response cost about eighteen times what the failure cost (about 380
  late answers against about 20).
- The page on `triaged-in-time` fired eight times in seven minutes: its
  two windows sat on their threshold.
- The desk's work is invisible in a trace: 12 minutes with no span.
- The desk's staffing was known to the desk and to nobody else.

## Actions

| # | Action | Owner (role) | Due | State |
|---|---|---|---|---|
| 1 | Rewrite [`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md): for a partial refusal, stay at level 1 and requeue every two minutes; level 3 is no longer its first step | platform engineer on call (incident owner) | 2026-12-22 | done, and rehearsed the same night (the runbook's *Last rehearsed*, run 3) |
| 2 | Level 3 becomes a decision of the complaints product owner, with the dispatch desk lead asked first: [`degradation.md`](../degradation.md) and the [on-call charter](../on-call-charter.md) | complaints product owner; platform engineer writes it | 2026-12-22 | done |
| 3 | Triage retries by itself: a complaint whose LLM call failed goes back on the queue with a delay, three times, before `triage_failed` | platform team | 2027-01-15 | open |
| 4 | Page on stranded complaints: `increase(triage_outcomes_total{outcome="failed"}[5m]) > 0` for five minutes, added to `slo/build.py` as a rule outside the burn rates. Until then the ticket on `triaged-in-time` with the panel *Complaints triage gave up on* above zero is handled as a page | platform team | 2027-01-08 | open; the interim rule is in the runbook |
| 5 | *Desk backlog* on the dashboard: orange at 3 minutes, red at 10; a new panel *Deadlines missed, per minute* linked to the late answers and their traces | platform engineer on call | 2026-12-22 | done ([`dashboard.md`](../dashboard.md)) |
| 6 | The desk's staffing reaches the platform: a gauge set by the desk lead at the start of each day, shown beside the desk's queue, and a line in the Monday handover | dispatch desk lead; platform team for the gauge | 2027-01-08 | open |
| 7 | A span and a log line when the desk re-routes a complaint, so that the wait at the desk is in the trace | platform team | 2027-01-15 | open |
| 8 | The list of the complaints answered after their deadline, by complaint id, payment products first (Loki: `{service_name="world"} \|= "complaint answered" \| within_deadline="no"`, from 01:24 until the desk's queue is empty) to the complaints product owner and the AI risk and governance lead, who decide what is said to the customers and to the regulator | complaints product owner | 2026-12-23 | open |
| 9 | The keyword rules are measured on labelled complaints, like a model: they are row 2 of the [inventory](../operating-model/inventory.md) and send back 35% to 49% | complaints model owner | the next quarterly review | open |
| 10 | A second chaos experiment on the rewritten runbook, with the desk at half staff | platform team | 2027-01-31 | open |

The actions are read at each Monday handover until they are closed.
