# Runbooks

Three runbooks for the complaint platform, each rehearsed on the lab on
2026-12-22. A runbook nobody has run is a guess: two of these three gave a
wrong instruction until we ran them.

## Why these three failures

One change of ours, and the one dependency we do not run, gone and
degraded. We give no frequency: the lab has no history, and a number here
would be invented. What we can say about likelihood is where each comes
from.

| Failure | Runbook | How likely | What it costs (measured, lab clock) |
|---|---|---|---|
| A triage prompt release names products the routing table does not know | [`triage-v2.md`](triage-v2.md) | It has already happened to Norvane (incident I1, [`change-workflow.md`](../operating-model/change-workflow.md)): the release passed every check the team had | 25% of complaints with no team while it lasts (121 of 478). Four minutes of it: 13 of 248 payment deadlines missed (5.3%, against 0.9% before), 2.4% of the 30-day budget of `reached-a-team` |
| The LLM provider refuses calls or cannot be reached | [`llm-unreachable.md`](llm-unreachable.md) | A dependency outside Norvane, called once per complaint and once per draft. No provider promises 100%; how often ours fails is not known | Refusing 30%: 2.2% of complaints stranded in no queue, and a page only after 17 to 30 minutes. Unreachable for 8 minutes: 962 of 965 complaints routed late (19% of the 30-day budget of `triaged-in-time`), 112 of 517 payment deadlines missed (21.7%) with the runbook as it is now |
| The LLM provider answers slowly | [`llm-slow.md`](llm-slow.md) | The same dependency, degraded rather than gone; how often is not known | Eight times slower for 8 minutes: 42% of drafts over 5 seconds, triage 18 s at the median instead of 0.7 s, **no deadline lost** (4 of 431). The runbook's own first version cost more: see below |

Not chosen: malformed LLM answers (`llm-malformed`: the validator and the
retry already contain it, and `valid-triage` pages), the desk short of
staff (`dispatch-short`: the desk lead's, though the
[post-mortem](../postmortems/2026-12-22-provider-overload.md) shows it is
ours too once level 3 is on), the nightly report failing (`report-fails`:
rerun it, per the [on-call charter](../on-call-charter.md)).

## What every runbook holds

The parts of [`_template.md`](_template.md), in the order an incident
needs them: **detection** (which alert, after how long, measured), **first
check**, **rollback** (the command and how to verify it), **the work done
wrong in between** and its repair, the **re-evaluation or retraining
trigger**, the **degradation** level to fall back to, who decides and for
how long, and **last rehearsed**: the date, the switch, the timeline, and
what the rehearsal changed in the runbook.

## How they were rehearsed

- On labs that had run for at least 70 minutes with no fault, so that the
  alerts' one-hour window was full ([`slos.md`](../slos.md)). Their
  six-hour window held only the lab's life: the slow page fired sooner
  than it would on a platform six hours old, and each runbook says so.
- The first rehearsal of each runbook had a lab of its own, started for
  it, so that one rehearsal's alerts did not colour the next. The later
  runs reused those labs once their queues were empty, and say so where an
  alert time is not clean.
- **By a script, not by hand:** [`tools/rehearse.py`](../../tools/rehearse.py)
  turns the fault on, waits for the page, and takes the runbook's steps
  after fixed delays (two minutes to acknowledge a page). It logs every
  action and every alert with its UTC time; the tables in the runbooks are
  those logs. The counts come from Prometheus through
  [`tools/window.py`](../../tools/window.py).
- **Deadlines are read 15 minutes later.** A complaint's deadline arrives
  15 business days, 15 lab minutes, after it does. "Payment deadlines
  missed among the complaints received during X" is
  `increase(complaint_deadlines_total{psd2="yes"}[...])` over X's window
  moved 15 minutes later.

## What the rehearsals changed

| Before the rehearsal we had written | The rehearsal showed | Changed |
|---|---|---|
| a slow provider pages on `drafts-fast` | it pages on `triaged-in-time`, after 5 min 56 s; `drafts-fast` only opens a ticket | [`llm-slow.md`](llm-slow.md), the [charter](../on-call-charter.md)'s chains |
| if triage's queue grows, go to level 3 | level 3 emptied the queue in 11 seconds and cost 126 of 325 payment deadlines (38.8%); the slow triage had cost 4 of 431 | level 3 forbidden for a slow provider |
| provider failing: level 3 two minutes after the page, then requeue | level 3 cost 27% to 39% of the payment deadlines of what it routed, three times out of three; waiting and requeueing cost less | [`llm-unreachable.md`](llm-unreachable.md); level 3 is now the product owner's decision ([`degradation.md`](../degradation.md)) |
| a failing provider pages within a minute | true when it is unreachable (58 s). Refusing 30% of calls, it paged after 30 minutes, with 79 complaints stranded | the ticket on `triaged-in-time` is delivered like a page ([charter](../on-call-charter.md)) |
| complaints left at `triage_failed` are "handled afterwards" | there was no way to handle them | [`lab/retriage.py`](../../lab/retriage.py) |
| (second version) provider refusing calls: stay at level 1, requeue every two minutes | 56 complaints put back in seven passes over 20 minutes; 14 payment deadlines missed of 1,206 (1.2%, the normal rate), against 3.1% with the first version | kept as written |

## What carries over from the lab, and what does not

The lab runs a business day in 60 seconds: complaints, the desk, the teams
and the deadlines are on that clock. The LLM's response time, the alerts'
windows and the engineer's two minutes are not. A page that takes 17
minutes costs the lab's customers 17 business days; a real platform's
customers would lose 17 minutes. So the **mechanisms** carry over
(complaints stranded with no retry, rules that misroute more than a third,
a desk that absorbs a tenth of the flow, a fast page blind to a 2%
failure), and so do the **counts per complaint**. The **shares of
deadlines lost** are the lab's: on a real platform they belong to an
outage that lasts days, not minutes.

## Next rehearsals

Each runbook is rehearsed again after any change to it, and at least once
a quarter, at the quarterly review's date. The next one is already owed:
the post-mortem's action 10, a second chaos experiment on
`llm-unreachable.md` with the desk at half staff, by 2027-01-31.
