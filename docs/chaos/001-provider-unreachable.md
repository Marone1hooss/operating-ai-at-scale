# Chaos experiment 001: the LLM provider cannot be reached for eight minutes

**Runbook tested:** [`runbooks/llm-unreachable.md`](../runbooks/llm-unreachable.md).
Its rehearsal covered a provider that refuses 30% of calls; this experiment
takes the other half of its title, a provider that answers nothing at all,
and checks the numbers the runbook and
[ADR 0001](../adr/0001-slo-objectives.md) promise.

**Written on 2026-12-22 at 01:05 UTC, before the run.** The first five
fields were committed before the injection; the sixth was added after it,
in a second commit.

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

*Added after the run.*
