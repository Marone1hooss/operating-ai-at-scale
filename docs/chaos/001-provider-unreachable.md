# Chaos experiment 001: the LLM provider cannot be reached for eight minutes

**Runbook tested:** [`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md).
Its rehearsal covered a provider that refuses 30% of calls; this experiment
takes the other half of its title, a provider that answers nothing at all,
and checks the numbers the runbook and
[ADR 0001](../adr/0001-slo-objectives.md) promise.

**Written on 2026-12-22 and committed at 01:02 UTC, before the run.** The
first five fields were committed before the injection (01:22:41 UTC); the
sixth was added after it, in a second commit.

## 1. Steady state

On a lab that has run for more than 70 minutes with no fault on:

- `triaged-in-time` at or above its objective of 99.9% over the last hour;
- no complaint at `triage_failed`
  (`docker compose exec gateway python -m lab.retriage` prints 0);
- `answered-in-time` at or above its objective of 98%;
- about 118 complaints a minute arriving (measured 2026-12-21,
  [`slos.md`](../slos.md)).

The values read on the lab just before the injection are recorded in the
result.

## 2. Hypothesis

With the LLM provider unreachable for eight minutes, and the runbook
followed by an engineer who acts two minutes after the page:

1. **the fast page on `triaged-in-time` fires within 2 minutes** of the
   injection. ADR 0001 computed 52 seconds for a total outage at 99.9%; two
   minutes leaves room for the SDK's retries and the 15-second evaluation;
2. **fewer than 600 complaints are stranded** at `triage_failed` before
   level 3 takes over: about five minutes of traffic, under 12% of the
   30-day error budget of 5,082 complaints, so under the 20% that makes a
   post-mortem compulsory;
3. **one minute after `lab.retriage requeue`, none is left** at
   `triage_failed`;
4. **`answered-in-time` stays at or above 98%** for the complaints that
   arrived during the outage: their legal deadline is 15 business days
   away, and losing five of them in a queue should not cost a deadline.

## 3. Injection

`docker compose stop llm`: the stand-in for the provider stops answering,
for triage and for the drafter. After eight minutes,
`docker compose start llm`. The runbook's steps are run by a script, with
fixed delays, so that the run can be repeated: level 3 two minutes after
the page, `lab.retriage requeue` 30 seconds later, back to level 1 one
minute after the provider returns.

## 4. Blast radius

One copy of the lab on one laptop: its simulated customers (about 950
complaints in eight minutes), its simulated agents and dispatch desk. The
complaints are the public dataset; no real customer, no real provider, and
no call leaves the machine. The other copies of the lab running the same
night are separate Compose projects and are not touched. At level 3 the
rules misroute about 35% ([`degradation.md`](../degradation.md)), so the
desk's queue is expected to grow: that is inside the radius, and it is
what the abort condition watches.

## 5. Abort condition

Decided before the run; any one stops the experiment (the provider is
started again and the platform returned to level 1):

- **no page five minutes after the injection**: the detection the runbook
  relies on does not exist, and going on would only strand complaints;
- **the dispatch desk's queue above 300**: 25 minutes of desk work at 12
  complaints a minute;
- **any complaint still at `triage_failed` one minute after the requeue**:
  the repair step does not work.

## 6. Result

**Run on 2026-12-22, injection at 01:22:41 UTC**, on the lab at commit
`3696578`, started at 23:40:05 UTC the day before (102 minutes old). The
same lab had served the rehearsal of `triage-v2.md` from 00:51 to 00:56:
alerts on `reached-a-team` and `desk-queue-short` from that rehearsal were
still firing at the start. Nothing was firing on `triaged-in-time`, the
objective this experiment reads, and the desk's queue was empty.

**Steady state, read at 01:22:41:** `triaged-in-time` 100% over the last
hour; `answered-in-time` 98.46%; 0 complaints at `triage_failed`; 114
complaints a minute over the 20 minutes before.

| # | Hypothesis | Measured | Verdict |
|---|---|---|---|
| 1 | fast page on `triaged-in-time` within 2 minutes | ticket after 27 s, slow page after 58 s, **fast page after 1 min 13 s** (01:23:54) | **confirmed** |
| 2 | fewer than 600 complaints stranded before level 3 | 224 at the first check (01:25:55), **243 requeued** (01:26:35): 4.8% of the 30-day budget. 274 complaints of the outage were not routed within 60 s: 5.4% | **confirmed** |
| 3 | none left one minute after the requeue | `0 complaints at triage_failed` at 01:27:42, 67 s after the requeue; 0 again at 01:36:56 | **confirmed** |
| 4 | `answered-in-time` at or above 98% for the outage's complaints | **66.9%**: of the 515 payment-product complaints received during the outage, 171 missed their deadline. Stranded then requeued through the rules (received in the first 3 min 16 s): 60 of 200 missed. Received at level 3 (01:25:57 to 01:31:47, one minute longer than the outage): 135 of 385 missed | **refuted** |

**Timeline (UTC).**

| Time | What happened |
|---|---|
| 01:22:41 | `docker compose stop llm` issued; the container is down at 01:22:48 |
| 01:23:08 | ticket on `triaged-in-time` |
| 01:23:39 | slow page; 84 complaints already given up on |
| 01:23:54 | fast page |
| 01:25:41 | first check: `docker compose ps llm --all` shows `Exited` |
| 01:25:55 | `224 complaints at triage_failed` |
| 01:25:57 | level 3 |
| 01:26:35 | `lab.retriage requeue`: 243 put back, routed by the rules |
| 01:27:42 | 0 left |
| 01:28:07 | fast page on `desk-queue-short` (its slow page was already firing from the earlier rehearsal) |
| 01:30:46 | `docker compose start llm`, 8 min 5 s after the injection; desk queue 283 |
| 01:31:47 | level 1 |
| 01:33:30 | desk queue peaks at **306** |
| 01:39:23 | ticket on `answered-in-time` |
| 02:02:06 | desk queue at 0, 30 minutes after level 1 |

**Abort conditions.** None was met during the eight minutes, and the
experiment ran to its end. One was met afterwards: the desk's queue passed
300 (306 at 01:33:30), 2 min 44 s after the provider was back and 1 min 43
s after level 1. The abort action, starting the provider and returning to
level 1, had already been taken. The condition was badly chosen: teams go
on sending back what the rules routed for two minutes after level 3 ends,
so a limit on the queue's length fires after the damage is in the queue.
The next experiment aborts on the flow, not the stock: the desk receiving
more than three times what it re-routes for two minutes.

**What we learned.**

- Detection and repair work as the runbook and
  [ADR 0001](../adr/0001-slo-objectives.md) said: a page in about a minute,
  a requeue that leaves nothing behind.
- **The runbook's degradation step was the costly part.** We had written
  hypothesis 4 believing that five lost minutes out of fifteen days could
  not cost a deadline, and that the rules were a safe place to wait. The
  rules sent 400 of 933 complaints to the wrong team (43%), the desk
  received 61 a minute for 12 re-routed, and a third of the outage's
  payment complaints were answered late.
- The same night we ran the same outage on another copy of the lab without
  level 3: triage waited, and the stranded complaints were requeued 29
  seconds after the provider returned (01:40:06 to 01:50:03 UTC). 112 of
  517 payment deadlines were missed (21.7%), against 171 of 515 here, and
  the desk's queue stayed at 0. That run was a comparison, not an
  experiment: no hypothesis was written before it.

**What changed.** [`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md):
level 3 is no longer the step after the page. Triage waits for five
minutes, then the complaints product owner decides between a longer wait
and the rules, with both costs in front of them
([`degradation.md`](../degradation.md)). The runbook's foot carries this
experiment's date.
