# Degradation hierarchy

Two platforms, two hierarchies. The complaint platform's comes first; the
credit platform's, changed by [ADR 0004](adr/0004-scorecard.md), follows.

Every figure for the complaint platform was measured on our lab on
**2026-12-21 between 21:49 and 22:12 UTC**; the method, the commands and
what the measurement does not cover are in *How we measured*. What level 3
does to legal deadlines was measured on **2026-12-22**, when the runbooks
were rehearsed, and it changed the level's row: see *Level 3, measured
again*. In the lab one business day lasts 60 seconds and customers send
about 118 complaints a minute.

| Level | What runs | What is lost (measured) | Go down to it when | Never use it for | Who decides | How long at most |
|---|---|---|---|---|---|---|
| 1 · Full service | the LLM reads every complaint and routes it; the LLM writes a first draft of each reply | nothing. 1,294 complaints in 11 minutes, all routed, 95% within 1.32 s; teams sent back 1.8%; drafts 95% within 1.11 s; LLM cost $1.11 an hour | the normal state | | going back **up** to it follows the runbook's exit conditions, never a guess | no limit |
| 2 · Template drafts | the LLM still routes; the drafter returns a fixed template for the issue | every LLM draft: 482 drafts in 4 minutes, all from the template, none from the LLM. The agent gets a reply that does not mention the customer's case and writes the rest by hand. Nothing else moved: 462 complaints routed, 0 unassigned. Gained: drafts in 0.01 s, and 45% of the LLM cost ($0.50 of $1.11 an hour) | the provider is slow or cannot be reached, and agents wait more than 5 seconds for a draft ([`runbooks/llm-slow.md`](runbooks/llm-slow.md), [`runbooks/llm-unreachable.md`](runbooks/llm-unreachable.md)) | a triage failure: it changes nothing for triage. A provider that refuses part of the calls: the drafter already falls back by itself for the drafts that fail (2.2% of them) | the engineer on call, alone; the complaints product owner is told | one business day, then the product owner decides again |
| 3 · Keyword rules | hand-written rules route (`lab/rules.py`); no LLM call at all; drafts stay on the template | the quality of routing: **35% of the complaints the rules routed were sent back** by the team that opened them (about 205 of 575), against 1.8% with the LLM. Each one loses half a day to two days before the desk sees it. The desk received 30 to 49 complaints a minute and re-routes 12: its queue went from 0 to 93 in 5 minutes, `desk-queue-short` opened a ticket after 3 min 30 s and paged after 4 min 45 s. **And the deadlines: 27% to 39% of the payment-product complaints received at this level missed theirs** in three runs of about five minutes (84 of 315, 135 of 385, 126 of 325), against 1% to 1.4% normally. LLM cost: $0 | the LLM provider has been unreachable for 5 minutes **and** the complaints product owner chooses the rules over a longer wait ([`runbooks/llm-unreachable.md`](runbooks/llm-unreachable.md) has the two costs side by side) | a slow provider (the queue costs less); a provider that refuses part of the calls (stay at level 1 and requeue); a bad prompt release (roll it back) | **the complaints product owner**, after asking the dispatch desk lead how many people are at the desk. The engineer on call switches, and no longer decides alone | no length is safe: the product owner decides again every 5 minutes, with the panel *Desk backlog* in front of them, and the level is left as soon as the provider answers |
| 4 · Everything to the desk | no automated triage: every complaint goes to the people at the dispatch desk | all of the automation: 273 complaints in 2 min 30 s went to the desk, which re-routed 30. Its queue went from 93 to 385. **Each minute at this level adds about nine minutes of desk work** (118 arrive, 12 leave). `desk-queue-short` fired its fast page 2 minutes after the switch | the routing cannot be trusted at all and there is nothing to roll back to: the LLM's answers and the rules are both wrong, or automated processing has to stop (a data incident) | a provider outage: level 3 misroutes a third, level 4 delays nine in ten. Saving money | the engineer on call switches and calls the complaints product owner at once; **the product owner decides to stay** | one hour, and only by the product owner's decision ([on-call charter](on-call-charter.md)) |

**Level 3, measured again.** On 2026-12-21 we measured what the rules do
to routing and wrote that level 3 was "still the right answer to a provider
outage", for 30 minutes at most, on the engineer's decision. We had not
measured what it does to deadlines: the laptop slept before they arrived.
On 2026-12-22 the runbooks sent the platform to level 3 four times:

| Run (2026-12-22) | Time at level 3 | Routed by the rules | Sent back | Desk queue at its worst | Payment deadlines missed, complaints received at level 3 |
|---|---|---|---|---|---|
| rehearsal, provider refusing | 5 min 24 s | 715 | 263 (37%) | 178 | 84 of 315 (26.7%) |
| rehearsal, provider slow | 5 min 18 s | 601 | 297 (49%) | 212 | 126 of 325 (38.8%) |
| chaos 001, provider unreachable | 5 min 50 s | 933 | 400 (43%) | 306 | 135 of 385 (35.1%) |
| incident, desk at half staff ([post-mortem](postmortems/2026-12-22-provider-overload.md)) | 14 min 59 s | 1,848 | 711 (38%) | 575 | 392 of 910 (43.0%) |

The mechanism is the one the first measurement showed and we did not
follow to its end. A misrouted complaint loses half a day to two days at
the wrong team, then waits at the desk, which receives 40 to 60 a minute
and re-routes 12. Its queue passed 100, more than eight minutes of desk
work, two to four and a half minutes after each switch. A complaint has 15
days in all and its team needs up to 12 of them.

**Level 3 is not a place to wait.** A slow triage cost no deadline
([`runbooks/llm-slow.md`](runbooks/llm-slow.md)); eight minutes with no
triage at all, then a requeue, cost 21.7% of the outage's payment
deadlines, against 33.1% with level 3
([`runbooks/llm-unreachable.md`](runbooks/llm-unreachable.md)). The level
stays in the hierarchy for an outage that lasts, and going down to it is
now a business decision.

## How we measured

Complaint lab, branch `l01-slos` (the objectives of
[`slos.md`](slos.md)), started on 2026-12-21 at 21:46:56 UTC. Prometheus
sampled every 15 seconds by a script; each figure is an `increase()` or a
quantile over the level's own window. The level is set with
`docker compose exec gateway python -m lab.faults level <n>`; every fault
switch was off throughout.

| UTC | Level | Length | What we read |
|---|---|---|---|
| 21:49:50 to 22:00:50 | 1 | 11 min | 1,294 received (1.96/s); 1,267 LLM drafts; 23 sent back; desk queue 0; LLM cost $0.111 (triage) + $0.092 (drafts) |
| 22:00:58 to 22:04:58 | 2 | 4 min | 464 received; 482 drafts, all `template`; draft p95 0.01 s; 2 sent back; LLM cost $0.039, triage only |
| 22:04:58 to 22:09:58 | 3 | 5 min | 580 received; 573 routed by `rules`, 4 by the LLM (in flight at the switch); 151 sent back in the window; desk re-routed 56; desk queue 93 at the end |
| 22:09:58 to 22:12:28 | 4 | 2 min 30 s | 273 received, 273 to `dispatch`; 55 more sent back (complaints the rules had routed, opened by their team in these minutes); desk re-routed 30; desk queue 385 |

How the 35% is counted: a team opens a complaint 30 to 120 seconds after
it is routed, so the complaints routed by the rules were all opened by
22:12. Between 22:04:58 and 22:12:28 teams sent back 205 complaints, for
575 routed by the rules. About 3 of the 205 are the LLM's own (its normal
2.1 a minute, for the last complaints it routed before the switch).

Alerts seen, all on the levels' own effects: `routed-right` ticket at
22:06:43; `desk-queue-short` ticket at 22:08:28, slow page at 22:09:43,
fast page at 22:11:58.

**What this measurement does not cover.**

- **The lab was 14 to 26 minutes old.** The alerts' one-hour and six-hour
  windows held only that much data, so they fired sooner than they would
  on a platform that has run for hours ([`slos.md`](slos.md), last
  section). The counts and the queue lengths do not depend on that; the
  alert delays do.
- **The effect on legal deadlines, for levels 2 and 4.** Level 3's was
  measured on 2026-12-22 (above). A deadline arrives 15 business days
  (15 minutes) after its complaint. The deadlines reached during the run
  belonged to complaints received at level 1: 623 met and 5 missed for
  payment products between 22:00:58 and 22:12:28. The laptop went to
  sleep at 22:12:28, before the complaints of levels 3 and 4 reached
  theirs.
- **The way back.** Level 4 was planned for 3 minutes, then 3 minutes at
  level 1 to watch the queue drain; the sleep cut both. At 12 complaints a
  minute a queue of 385 takes about 32 minutes to empty if nothing else
  arrives: arithmetic, not a measurement.
- **The agent's extra work at level 2.** The lab's agents answer in the
  same time with a template as with an LLM draft, so the lab cannot show
  what a template costs them.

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
