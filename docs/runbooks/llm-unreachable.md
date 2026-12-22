# Runbook: the LLM provider refuses calls or cannot be reached

Triage asks the LLM once per complaint; the SDK tries three times in all.
When the three fail, triage marks the complaint `triage_failed` **and
never looks at it again**: it is in no queue, no team and no desk will see
it, and its 15 business days keep running. That is the damage this runbook
exists for. The drafter is safe by itself: it falls back to its template.

Two shapes, with very different detection:

- **refusing part of the calls** (HTTP 529 "overloaded"; switch
  `llm-overloaded`, 30% of calls): 2.2% of complaints are stranded, 2 to 4
  a minute, and nothing looks broken;
- **unreachable** (`docker compose stop llm`): every complaint is stranded
  or waits in triage's queue.

Every figure comes from the runs of 2026-12-22 listed in *Last rehearsed*.
In the lab one business day lasts 60 seconds: "a complaint that waited 5
minutes" lost 5 of its 15 days.

## Detection

On `triaged-in-time` (99.9%), time after the failure starts:

| Provider | Ticket | Slow page (`SLOBurn6x`) | Fast page (`SLOBurn14_4x`) | Stranded when the page fired |
|---|---|---|---|---|
| unreachable (chaos 001) | 27 s | 58 s | 1 min 13 s | 84 |
| refusing 30% (rehearsal) | 6 min 17 s | **30 min 15 s** | none in 32 minutes | **about 79** |
| refusing 30% (incident of 2026-12-22) | 2 min 22 s | **16 min 49 s** | none in 19 minutes | **62** |

**A partial refusal pages too late.** With 2.2% of complaints failing, the
burn rate is 22: above the fast page's 14.4, but the fast page also needs
1.44% of a whole hour's complaints to have failed, and at 2.2% that takes
about 39 minutes (arithmetic: 1.44 / 2.2 of an hour). In the lab a
complaint's deadline is 15 minutes away: **the first stranded complaints
had missed theirs before anyone was paged.** So, until the action in the
[post-mortem](../postmortems/2026-12-22-provider-overload.md) is done:

> **The ticket on `triaged-in-time` is not left for the next business day
> when the panel *Complaints triage gave up on* is above zero.** That
> combination is handled like a page.

**What it looks like** on the dashboard
[*Complaint platform: observability*](../dashboard.md):

- row 3, *LLM calls by outcome*: `http_529` (refusing) or
  `connection_error` (unreachable) appears, for triage and the drafter
  together;
- row 3, *Complaints triage gave up on, per minute*: above zero. 2 to 4 a
  minute at 30% refusals; 65 to 75 a minute when the provider is
  unreachable (the other complaints wait in triage's queue, whose workers
  are busy failing);
- row 3, *Drafts by source*: `template` appears;
- row 4, *Triage queue*: flat at 0 when the provider refuses; climbing
  (424 after 8 minutes) when it is unreachable.

## First check

1. **Us or the provider?**
   `docker compose exec gateway python -m lab.faults list`, then
   `docker compose ps llm --all` (the lab's stand-in for the provider), then
   the provider's status page. A release of ours in the last hour that
   touched the model name, the key or the timeout: roll it back first.
2. **How many complaints are stranded?**
   `docker compose exec gateway python -m lab.retriage`
   prints `N complaints at triage_failed`.
3. **Since when?** The minute *Complaints triage gave up on* left zero is
   the age of the oldest stranded complaint. It decides everything below.

## Rollback

Nothing of ours was released: there is nothing to roll back. The repair is
the requeue.

## The work done wrong in between, and its repair

The stranded complaints. `lab.retriage requeue` puts them back on triage's
queue, oldest first, with their clock **not** reset:

```
docker compose exec gateway python -m lab.retriage requeue
docker compose exec gateway python -m lab.retriage          # must print 0
```

- **Provider refusing part of the calls:** requeue now, then every two
  minutes for as long as *LLM calls by outcome* shows `http_529`. Each
  pass succeeds for all but about 2%, which the next pass takes.
  Rehearsed over 20 minutes of refusals: triage gave up 56 times, the
  seven passes put 56 complaints back, none stayed stranded for more than
  about two minutes after the first pass, and 14 payment deadlines of
  1,206 were missed (1.2%): the normal rate.
- **Provider unreachable:** requeue as soon as *LLM calls by outcome*
  shows `ok` again. Measured after an 8-minute outage: 530 complaints put
  back 29 seconds after the provider returned, a triage queue of 697
  emptied in 71 seconds, 0 left.

Run the count again five minutes later: it must still print 0.

**What a wait costs**, measured on the payment-product complaints received
during an 8-minute outage and requeued when the provider came back:

| The complaint waited | Deadlines reached | Missed |
|---|---|---|
| less than 4.6 minutes | 270 | 8 (3.0%) |
| 4.6 to 8.7 minutes | 249 | 104 (41.8%) |
| not at all (the 20 minutes before a fault, same lab) | 1,207 | 16 (1.3%) |

A team opens a complaint within 2 days and answers within 10 more
(`lab/world.py`): a complaint has 3 days to spare, and every day stranded
beyond that is taken from its answer. **A legal deadline missed because of
the platform makes a post-mortem compulsory**
([on-call charter](../on-call-charter.md)).

## Re-evaluation or retraining trigger

None for the model: nothing about it changed, and it is the provider's.
Two triggers for a decision:

- **the provider's model is not the same when it comes back** (a new
  version behind the same name): `valid-triage` or `routed-right` moves in
  the hour after the recovery. Then the triage prompt is evaluated again
  on labelled complaints before anything else is released;
- **two outages in one quarter:** the choice of provider, and of a second
  one, goes to the quarterly review
  ([inventory](../operating-model/inventory.md), row 1).

## Degradation

**Provider unreachable: level 2 at once**, decided by the engineer on call
alone: the agents stop waiting for a draft that will not come. (When the
provider only refuses part of the calls, no level changes: the drafter
falls back by itself for the 2% of drafts that fail.) While the provider was
unreachable more than half of the drafts took over 5 seconds (79 of 144,
and 78 of 131 in chaos 001); at level 2 a draft takes 0.006 s
([`llm-slow.md`](llm-slow.md)).

**Level 3 (keyword rules) is no longer the engineer's decision alone.**
The first version of this runbook sent triage to level 3 two minutes after
the page. We rehearsed it three times, and each time it cost more than the
failure it answered:

| What was done | Payment-product complaints | Deadlines missed | Desk queue at its worst |
|---|---|---|---|
| provider unreachable 8 min; **waited, requeued on its return** | 517 received during the outage | **112 (21.7%)** | 0 |
| provider unreachable 8 min; **level 3 after 3 min**, requeue through the rules (chaos 001) | 515 received during the outage | **171 (33.1%)** | 306, empty 30 minutes after level 1 |
| provider refusing 30%; **level 3** for 5 min 24 s (rehearsal) | 315 received at level 3 | **84 (26.7%)** | 178, empty 19 minutes after level 1 |
| provider slow; **level 3** for 5 min 18 s ([`llm-slow.md`](llm-slow.md)) | 325 received at level 3 | **126 (38.8%)** | 212, empty 22 minutes after level 1 |

The rules send 37% to 49% of complaints to the wrong team (263 of 715, 400
of 933, 297 of 601 sent back). The desk re-routes 12 a minute and received
38 to 61: its queue passed 100, more than eight minutes of desk work,
between two and four and a half minutes after each switch to level 3.

So:

1. **Provider refusing part of the calls: stay at level 1 and requeue.**
   97.8% of complaints are triaged by the LLM as usual; the rules would
   misroute a third of all of them to save the 2.2%.
2. **Provider unreachable: stay at level 1 for triage and wait, for 5
   minutes** from the first failure. Complaints wait in the queue or at
   `triage_failed`; under 4.6 minutes of wait we measured 3% of deadlines
   missed.
3. **Still unreachable after 5 minutes: call the complaints product owner
   and the dispatch desk lead.** Level 3 is then their decision, with the
   table above: waiting loses the oldest complaints first, and all of them
   once they have waited 12.5 days (15, less the 2.5 the fastest answer
   takes: from `lab/world.py`, not measured); level 3 loses about a third of everything it routes, for
   as long as it lasts, and fills the desk. If they choose level 3, the
   stranded complaints are requeued through the rules at once, and the
   level is left as soon as the provider answers.

**Exit:** *LLM calls by outcome* shows only `ok` for five minutes; requeue;
`lab.retriage` prints 0; then level 1.

## Last rehearsed

All on 2026-12-22, on labs at commit `3696578` (after the lesson 2 upgrade;
the first on the lesson 1 code), every step run by a script with fixed
delays. Each lab had run for more than 70 minutes; the alerts' six-hour
window held only the lab's life, so the slow page fired sooner than it
would on a platform that has run for six hours.

**1. Provider refusing 30% of calls, first version of the runbook (level 3
after the page), 00:48:06 to 01:45:00 UTC.**

| UTC | What happened |
|---|---|
| 00:48:06 | `lab.faults on llm-overloaded` |
| 00:54:23 | ticket on `triaged-in-time` |
| 01:18:21 | slow page on `triaged-in-time`; it stopped and started three times in the next five minutes |
| 01:20:31 | first check: `86 complaints at triage_failed` (85 of 3,724 received: 2.2%; 79 of 3,630 drafts from the template) |
| 01:20:32 | level 3 |
| 01:21:09 | `lab.retriage requeue`: 87 put back; 01:21:45: 0 left |
| 01:24:52 | `lab.faults off llm-overloaded`; 01:25:56 level 1 |
| 01:27:45 | desk queue peaks at 178; pages on `desk-queue-short` at 01:29:39 and 01:31:37 |
| 01:45:00 | desk queue at 0 |

Deadlines of the payment-product complaints received while the provider
refused calls (reached 01:03:06 to 01:35:32): 62 missed of 1,976 (3.1%),
against 12 of 1,185 (1.0%) in the 20 minutes before: about 42 more than
the normal rate gives, for about 45 payment complaints among the 86
stranded. **Nearly every stranded payment complaint missed its deadline**:
most had waited more than 15 minutes when the page came.

**2. Provider unreachable for 8 minutes, this version (wait, level 2,
requeue), 01:40:06 to 01:50:03 UTC.**

| UTC | What happened |
|---|---|
| 01:40:06 | `docker compose stop llm` |
| 01:42:28 | first check: `184 complaints at triage_failed` |
| 01:42:30 | level 2 |
| 01:48:15 | `522 complaints at triage_failed`; triage queue 424 |
| 01:48:16 | `docker compose start llm` |
| 01:48:45 | `lab.retriage requeue`: 530 put back |
| 01:49:55 | triage queue at 0 (1,164 complaints routed by the LLM in 107 seconds) |
| 01:50:01 | `0 complaints at triage_failed`; 01:50:03 level 1; 01:55:10 still 0 |

965 complaints received during the outage; 962 not routed within 60
seconds, 19% of the 30-day budget of `triaged-in-time` (5,082). This lab
had just been used for the slow-provider rehearsal, so its alert times are
not clean and are not quoted: the page times in *Detection* are chaos
001's.

**3. Provider refusing 30% of calls for 20 minutes, this version (level 1
throughout, requeue every two minutes), 02:05:10 to 02:27:08 UTC.**

| UTC | What happened |
|---|---|
| 02:05:10 | `lab.faults on llm-overloaded` |
| 02:11:31 | the engineer starts, 6 min 17 s after the failure: the delay at which the ticket fired in rehearsal 1 (same lab as rehearsal 2: its own alert times are not quoted) |
| 02:11:41 | first check: `13 complaints at triage_failed`; 02:11:48 `lab.retriage requeue`: 14 put back |
| 02:14:02 to 02:23:23 | five more passes, one every 2 min 15 s or so: 3, 9, 7, 6 and 9 put back |
| 02:25:27 | `lab.faults off llm-overloaded` |
| 02:26:02 | last pass: 8 put back |
| 02:27:08 | `0 complaints at triage_failed` |

2,368 complaints received while the provider refused calls; triage gave up
56 times and 56 complaints were put back; 46 were not routed within 60
seconds, 0.9% of the 30-day budget of `triaged-in-time`; 75 of 2,335
drafts came from the template. The level stayed at 1 and the desk queue
at 0. Deadlines of the payment-product complaints received during the
refusals (reached 02:20:10 to 02:40:27): **14 missed of 1,206 (1.2%)**,
against 16 of 1,207 (1.3%) on the same lab in the 20 minutes before its
first fault of the night. Rehearsal 1, the same failure answered with
level 3 after the page: 62 of 1,976 (3.1%).

**What the rehearsals changed in this runbook:** its main instruction.
Level 3 was the first step after the page; it is now a decision of the
product owner after five minutes of total outage, and never the answer to
a partial refusal. The ticket on `triaged-in-time` is treated as a page
when complaints are being given up on. The requeue, which did not exist
before this project step (`lab/retriage.py`), is the repair in both cases.

**Chaos experiment:** [001](../chaos/001-provider-unreachable.md),
2026-12-22, injection at 01:22:41 UTC: the provider unreachable for eight
minutes, handled with the first version of this runbook. Detection and
requeue as expected (fast page after 1 min 13 s, 243 complaints put back,
0 left); the degradation step refuted (171 of 515 payment deadlines
missed). It is the second row of the table in *Degradation*.
