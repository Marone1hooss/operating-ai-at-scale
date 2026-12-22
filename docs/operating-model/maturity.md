# Operational maturity assessment

How far Norvane Finance, as this repository shows it, does what the four
lessons describe. Six dimensions, one per part of the course. The scoring
rule is the ML Test Score's: **0** when a practice is absent, **half a
point** when it is done by hand and documented, **a full point** when it
runs automatically and repeatedly. **The lowest dimension is the
organisation's level.**

Scored on **2026-12-22**, after the runbooks were rehearsed and the
post-mortem written. Every score cites something a reader can open or
run; a score nobody could check would be an opinion.

## The scores

| Dimension | Asks | Score | Evidence |
|---|---|---|---|
| **Governance** (lesson 3) | classification, cards and data sheets, the audit trail | **0.5** | Automated: every credit decision is recorded in a hash-chained trail before it is released (`lab/audit.py` in the credit lab, labs repository commit `4004141`; `python -m lab.audit head` gave record 5056 on 2026-12-21). By hand: the [classification](../governance/classification.md), the [data sheet](../governance/datasheet.md), the [model card](../governance/model-card.md) of one credit model, the scorecard's figures in the [review](reviews/2026-12-21-quarterly.md). Not a full point: the cards are rerun by a person, and the trail's anchor is copied nowhere |
| **Inventory and ownership** (lesson 4) | is every model that can decide listed, with one owner? | **0.5** | By hand and documented: nine rows in the [inventory](inventory.md), reconciled against the audit trail by a query whose dated output is on the page; every row has an accountable role since the review. Not a full point: nothing reruns the query or compares it with the list |
| **Review and retirement** (lesson 4) | the cadence, the quarterly decision, retirements carried out | **0.5** | By hand and documented: the first [quarterly review](reviews/2026-12-21-quarterly.md), a decision on all nine rows, the next one dated. Two retirements are decided ([ADR 0004](../adr/0004-scorecard.md), the fraud model) and **none is carried out yet**: the score stays at half until one is |
| **Change and release** (lesson 4) | does every change go through a lane, with an independent approval? | **0.25** | By hand: the [change workflow](change-workflow.md) is written, and every change to this repository arrived through a pull request that says what, why and how it was checked. **Half of that half is missing:** no change was approved by anyone but its author (one-person project, [`team.md`](team.md)), and nothing prevents a merge without approval |
| **Reliability** (lesson 1) | SLOs, error budgets, on-call, runbooks | **0.5** | Automated: nine objectives in `slo/slos.py`, from which `slo/build.py` writes 25 burn-rate alerts, evaluated every 15 seconds; a total provider outage paged in 58 seconds ([chaos 001](../chaos/001-provider-unreachable.md)). By hand and documented: three [runbooks](../runbooks/README.md) rehearsed on 2026-12-22, the [degradation levels](../degradation.md) switched by a person, the [on-call charter](../on-call-charter.md). Not a full point: no rehearsal is scheduled; a complaint whose LLM call failed is repaired by a command a person types (`lab.retriage`); and a provider refusing part of the calls paged only after 17 to 30 minutes ([post-mortem](../postmortems/2026-12-22-provider-overload.md), actions 3 and 4, open) |
| **Observability** (lesson 2) | traces, logs, dashboards, propagation | **0.5** | Automated: one trace per complaint from the gateway to its answer, across the queue (in the incident, 69 stranded complaints, 69 traces found, each continued by the requeue 19 minutes later); log lines carry the trace and the complaint; the [dashboard](../dashboard.md) is built from code and reads the objectives' file; prompt and reply are kept out of the spans by default ([ADR 0002](../adr/0002-telemetry.md)). By hand: the post-mortem's evidence was collected query by query; one chaos experiment, run once. Not a full point: the dispatch desk's work leaves no span and no log line; nothing alerts when the telemetry itself stops (row 5 of the dashboard is looked at, not alerted on); no check rebuilds the dashboard or the rules in a pull request |

## Norvane's level

**0.25: change and release.** Good dashboards and a full audit trail do not
raise it. Both of Norvane's incidents, the triage prompt and the form, were
changes approved by their own author; this repository documents the cure
and has not yet practised its central rule. Our own incident of 2026-12-22
is a third case: the runbook that sent triage to the keyword rules was
written, approved and merged by one person, and nobody who knew the
dispatch desk had read it.

**What this step did.** Before it, three dimensions were at or near zero:
no inventory (the teams would have listed two models of nine), no review
ever held, no model ever considered for retirement. The inventory, the RACI
and the first quarterly review raise *inventory and ownership* and *review
and retirement* to 0.5. They do not raise the minimum, because the minimum
is now somewhere else.

**What raises the level next, in order.**

1. **A second person approves every change** (to 0.5). The RACI already
   names who: the product owner of the row, never the author. On this
   repository that is a second member with review rights and a branch rule
   that requires one approval.
2. **An automatic check in every pull request** (towards 1): rebuild the
   rules from `slo/slos.py` and fail if `prometheus/rules.yml` differs;
   fail if a prompt's product names are not all in the routing table. The
   second check is the test that would have stopped incident I1.
3. **Carry out one retirement** (the scorecard): *review and retirement*
   then rests on something done, not something decided.
4. **Schedule the inventory query** and compare its result with the list:
   *inventory and ownership* to a full point.

## What this is not

It is not a launch-readiness checklist, which scores one system before it
goes live, and it is not an MLOps maturity level, which scores how
automated a training pipeline is. Norvane could retrain every night,
automatically, and still score zero on *review and retirement*. Automation
takes a dimension from half to full; it does nothing for a dimension
nobody practises.
