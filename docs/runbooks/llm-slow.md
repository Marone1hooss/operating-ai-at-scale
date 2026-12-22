# Runbook: the LLM provider answers slowly

The provider answers, but eight times slower (the `llm-slow` switch).
Agents wait for their drafts, and triage, which has eight workers, routes
fewer complaints than arrive.

Every figure below comes from the rehearsal of 2026-12-22 (last section).
**That rehearsal changed this runbook's main instruction**: see
*Degradation*.

## Detection

| What fires | On which objective | After the slowdown starts |
|---|---|---|
| ticket (`SLOBurn1x`) | `triaged-in-time` (99.9%) | 26 s |
| ticket | `drafts-fast` (99%) | 2 min 8 s |
| **slow page (`SLOBurn6x`)** | **`triaged-in-time`** | **5 min 56 s** |
| fast page (`SLOBurn14_4x`) | `triaged-in-time` | 8 min 10 s |
| page | `drafts-fast` | **none in the 8 minutes before level 2** |

**The first page is not the one we expected.** We wrote this runbook for a
page on `drafts-fast`; it is `triaged-in-time` that pages, because the
queue in front of triage grows until complaints wait more than 60 seconds.
`drafts-fast` burned at 42 times its sustainable rate and did not page: at
99% its fast page needs 14.4% of an hour's drafts to be slow.

**What it looks like** on the dashboard
[*Complaint platform: observability*](../dashboard.md):

- row 3, *LLM call time* climbs for both services (95th percentile: triage
  10.6 s, drafter 21.5 s, retries included) while *LLM calls by outcome*
  stays `ok`: slow, not refused;
- row 2, *Latency* for the drafter sits at 10 s, the time an agent waits
  before giving up; half the drafts take more than 4.6 s (normal: 0.63 s);
- row 4, *Triage queue* leaves zero and climbs: 95 after 8 minutes, about
  12 a minute; row 2, *Triage: receipt to routing* climbs with it (median
  18 s against 0.7 s; 95th percentile 53 s).

## First check

1. Us or the provider?
   `docker compose exec gateway python -m lab.faults list`, then the
   provider's status page. *LLM calls by outcome* all `ok` with *LLM call
   time* up means the provider is slow.
2. **The triage queue**, row 4. Its length divided by 96 (what triage
   routes in a minute when the provider is slow) is the wait, in minutes,
   of the complaint that arrives now.

## Rollback

Nothing of ours was released: there is nothing to roll back.

## The work done wrong in between

At level 1, during 8 minutes of slow provider:

- **drafts:** 333 of 792 took more than 5 seconds (42%); 48 came from the
  template after the drafter gave up on the LLM. Agents lost seconds on
  each complaint. Nothing to reprocess;
- **triage:** 96 of 878 complaints (11%) were routed after more than 60
  seconds. All were routed, to the right team at the usual rate. **None of
  them missed its deadline because of it**: of the 431 payment-product
  complaints received in those 8 minutes, 4 missed their legal deadline
  (0.9%), the normal rate.

## Re-evaluation or retraining trigger

None for the model. If slow answers return every week: the drafter's
5-second timeout and the choice of the provider's model go to the
complaints model owner, and the number of triage workers
(`TRIAGE_WORKERS`, 8) to the platform team. Doubling the workers is the
change we would test first; it has not been tested.

## Degradation

**Level 2 at once** (template drafts), decided by the engineer on call
alone, one business day at most ([`degradation.md`](../degradation.md)).
Measured: 70 seconds after the switch every draft came from the template,
in 0.006 s. It does nothing for triage: the queue went from 95 to 121 in
the next 90 seconds.

**Do not go to level 3 for a slow provider.** We did, in the rehearsal, as
this runbook then said. It emptied the triage queue in 11 seconds, and it
was the most expensive action of the night:

| Complaints received... | Payment-product deadlines reached | Missed |
|---|---|---|
| in the 20 minutes before the fault | 1,211 | 16 (1.3%) |
| during the slow provider, at level 1 (8 min 4 s) | 431 | 4 (0.9%) |
| **during level 3 (5 min 18 s)** | **325** | **126 (38.8%)** |

At level 3 the rules routed 601 complaints and the teams sent back 297 of
them. The desk's queue reached 212 (18 minutes of desk work), and a
complaint that waits there longer than its remaining days misses its
deadline. A slow triage cost complaints seconds; the keyword rules cost
126 customers their legal answer.

So: **triage stays at level 1.** Watch the queue: each 100 complaints in
it is about one minute of wait, one business day of the 15. In the
rehearsal the queue reached 121 (about 75 seconds of wait) and cost no
deadline. A team opens a complaint within 2 days and answers within 10
more (`lab/world.py`), so a complaint routed right has 3 days to spare: at
**300 in the queue**, three days of wait, call the secondary and the
complaints product owner. The choice between a longer wait and level 3 is
then theirs, with the table above in hand.

**Exit:** the provider's status page is green and *LLM call time* is back
under 2 seconds for five minutes; then level 1.

## Last rehearsed

**2026-12-22, 01:01:13 to 01:16:13 UTC**, switch `llm-slow`, on the lab at
commit `3696578` (after the lesson 2 upgrade), started at 23:49 UTC: 71
minutes old, no alert firing before. The steps were run by a script
following this runbook as it was then written: level 2 two minutes after
the first page, level 3 if the triage queue was over 50 ninety seconds
later.

| UTC | What happened |
|---|---|
| 01:01:13 | `lab.faults on llm-slow` |
| 01:01:39 | ticket on `triaged-in-time` |
| 01:03:21 | ticket on `drafts-fast` |
| 01:07:09 | slow page on `triaged-in-time` (triage queue 39 to 53) |
| 01:09:15 | first check: triage queue 87 |
| 01:09:17 | level 2 |
| 01:09:23 | fast page on `triaged-in-time` |
| 01:10:49 | triage queue 121 |
| 01:10:55 | **level 3** |
| 01:11:06 | triage queue 0 |
| 01:12:52, 01:13:37 | tickets on `routed-right` and `desk-queue-short` |
| 01:14:23 | fast page on `triaged-in-time` stops |
| 01:15:11 | `lab.faults off llm-slow` (the provider recovers) |
| 01:16:13 | level 1 |
| 01:18:00 | desk queue peaks at 212; slow page on `desk-queue-short` at 01:18:05, fast page at 01:21:23 |
| 01:28:25 | ticket on `answered-in-time`: the deadlines of level 3's complaints are arriving |
| 01:37:55 | desk queue at 0, 20 minutes after its peak |

**What the rehearsal changed in this runbook:** the detection table (the
first page is `triaged-in-time`, after six minutes, not `drafts-fast`), the
first check (the triage queue), and the degradation: level 3 was the
runbook's answer to a growing queue and is now forbidden for this failure
without the product owner.
