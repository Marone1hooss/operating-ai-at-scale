# Norvane Finance: two AI systems, operated and governed

This repository is the project of the course *Operating AI Systems at
Scale*. **Norvane Finance** is a fictional European consumer-finance
company with two AI systems:

- the **complaint platform**: a large language model (LLM) reads each
  customer complaint, routes it to a team and drafts a first reply; people
  answer, and a 15-business-day legal clock runs. Its lab is in this
  repository and runs on a laptop with Docker;
- the **credit platform**: a gradient-boosted model (`gbm`) approves,
  refers or declines credit applications. Its lab is the course's
  `l03-governance` lab (labs repository, commit `4004141`); it is not
  copied here, and every figure taken from it is dated in the document
  that quotes it.

The complaints are real, written by consumers to the US Consumer Financial
Protection Bureau (CFPB) and published in the public domain; everything
else about Norvane is invented.

**What this repository holds** is how we operate and govern the two
systems: objectives and what pages, runbooks rehearsed on the lab, what
each degradation level loses, a dashboard, a post-mortem, a model card, an
AI Act classification, and who answers for what. **The slides of the
defence are [`docs/defence/norvane-defence.pdf`](docs/defence/norvane-defence.pdf).**

## Team

| Name | GitHub | Role |
|---|---|---|
| Marouane Housni | [@Marone1hooss](https://github.com/Marone1hooss) | Every role: this project is done alone, by the teacher's decision |

**Roles.** [`docs/operating-model/team.md`](docs/operating-model/team.md)
defines the four roles Norvane needs: the **AI product owner** (one for
complaints, one for credit), the **model owner**, the **AI platform and
reliability engineer**, and the **AI risk and governance lead**. In a group
each member would hold one; here one person holds all four, and the
documents are written for the team Norvane would have. Roles are named as
roles everywhere, never as people.

**Working alone.** Every change still goes through a pull request, so that
the history shows what changed and why. The rule that another member
reviews it cannot apply: each pull request is reviewed by its author
against its checklist before it is merged, and the box "reviewed by
another group member" is left unticked. The
[maturity assessment](docs/operating-model/maturity.md) scores that
honestly: it is our lowest dimension.

## What we found

Five results, each measured on the lab, each with its date in the document
it links to:

1. **Our own runbook did more damage than the failure it answered.** With
   the provider refusing 30% of calls, 37 of 1,147 payment-product
   complaints missed their legal deadline; in the 15 minutes at degradation
   level 3 that the runbook then ordered, 392 of 910 did
   ([post-mortem](docs/postmortems/2026-12-22-provider-overload.md)).
2. **Level 3 (keyword rules) is not a safe place to wait.** Four runs, 27%
   to 43% of payment deadlines missed. It is now a decision of the product
   owner, not of the engineer on call
   ([`degradation.md`](docs/degradation.md)).
3. **A burn-rate page is fast on a total outage (58 seconds) and blind to
   a partial one** (17 and 30 minutes at a burn rate of 22 to 33)
   ([ADR 0001](docs/adr/0001-slo-objectives.md), last section).
4. **Removing age and the sex-and-status answer from the credit model
   costs no accuracy we can measure** (AUC 0.787 to 0.797) and changes the
   decision of 89 applicants in 1,000
   ([ADR 0003](docs/adr/0003-sensitive-attributes.md)).
5. **A model was deciding credit applications with no owner and no card.**
   The inventory found it from what ran; the quarterly review retired it
   ([ADR 0004](docs/adr/0004-scorecard.md)).

## Where everything is: the checklist for the defence

**Step 1: reliability**

- [x] [`docs/slos.md`](docs/slos.md): four headline SLIs, two kept and two
  changed, each with its reason; the error-budget computation; matches
  [`slo/slos.py`](slo/slos.py)
- [x] [`docs/runbooks/`](docs/runbooks/README.md): three runbooks, each
  rehearsed on the lab on 2026-12-22:
  [`llm-unreachable.md`](docs/runbooks/llm-unreachable.md) (the LLM
  provider refusing calls or unreachable),
  [`llm-slow.md`](docs/runbooks/llm-slow.md),
  [`triage-v2.md`](docs/runbooks/triage-v2.md)
- [x] [`docs/degradation.md`](docs/degradation.md): four levels, each
  one's loss measured, who decides; the credit platform's levels after
  ADR 0004
- [x] [`docs/on-call-charter.md`](docs/on-call-charter.md), with both
  post-mortem triggers
- [x] [`docs/adr/0001-slo-objectives.md`](docs/adr/0001-slo-objectives.md)

**Step 2: observability**

- [x] the lab upgraded to lesson 2's, by one pull request
  ([#10](https://github.com/Marone1hooss/operating-ai-at-scale/pull/10)),
  reviewed by its author only (see *Team*)
- [x] [`grafana/dashboards/observability.json`](grafana/dashboards/observability.json),
  built by [`grafana/observability.py`](grafana/observability.py), and
  [`docs/dashboard.md`](docs/dashboard.md)
- [x] [`docs/postmortems/2026-12-22-provider-overload.md`](docs/postmortems/2026-12-22-provider-overload.md)
- [x] [`docs/chaos/001-provider-unreachable.md`](docs/chaos/001-provider-unreachable.md),
  and the runbook it tested updated
  ([`llm-unreachable.md`](docs/runbooks/llm-unreachable.md), at its foot)
- [x] [`docs/adr/0002-telemetry.md`](docs/adr/0002-telemetry.md)

**Step 3: governance**

- [x] [`docs/governance/model-card.md`](docs/governance/model-card.md),
  with the dated `lab.card` output
- [x] [`docs/governance/datasheet.md`](docs/governance/datasheet.md)
- [x] [`docs/governance/classification.md`](docs/governance/classification.md)
- [x] [`docs/governance/gap-analysis.md`](docs/governance/gap-analysis.md)
- [x] [`docs/adr/0003-sensitive-attributes.md`](docs/adr/0003-sensitive-attributes.md)

**Step 4: the operating model**

- [x] [`docs/operating-model/inventory.md`](docs/operating-model/inventory.md),
  with the dated `psql` output
- [x] [`docs/operating-model/team.md`](docs/operating-model/team.md),
  [`raci.md`](docs/operating-model/raci.md),
  [`change-workflow.md`](docs/operating-model/change-workflow.md)
- [x] [`docs/operating-model/reviews/2026-12-21-quarterly.md`](docs/operating-model/reviews/2026-12-21-quarterly.md),
  with the scorecard's dated card
- [x] [`docs/operating-model/maturity.md`](docs/operating-model/maturity.md)
- [x] [`docs/adr/0004-scorecard.md`](docs/adr/0004-scorecard.md), and
  [`docs/degradation.md`](docs/degradation.md) matching it

**Step 5: the defence**

- [x] this README links every document
- [x] [`docs/defence/`](docs/defence/README.md) holds the presentation as a PDF:
  [`norvane-defence.pdf`](docs/defence/norvane-defence.pdf)
- [ ] every line ticked in a pull request reviewed by another member:
  **not possible, one-person project** (see *Team*)
- [x] no company name, person or real figure from a host company anywhere
  in the repository

## Start the lab

Docker Desktop running, then in a terminal, in this folder:

```bash
docker compose up -d --build
```

Thirteen containers start. After about a minute:

| What | Where |
|---|---|
| Our dashboard, *Complaint platform: observability* | http://localhost:3000/d/platform-observability |
| Lesson 1's dashboard, *Complaint platform: SLOs* | http://localhost:3000/d/platform-slos |
| Traces and logs | http://localhost:3000/explore (Tempo, Loki) |
| The alerts | http://localhost:9090/alerts |

**Wait 70 minutes before reading an alert**: on a younger lab the burn
rates have too little data ([`docs/slos.md`](docs/slos.md)).

```bash
docker compose exec gateway python -m lab.faults list            # fault switches and level
docker compose exec gateway python -m lab.faults on llm-overloaded
docker compose exec gateway python -m lab.faults level 2
docker compose exec gateway python -m lab.retriage               # complaints stranded at triage_failed
docker compose exec gateway python -m lab.retriage requeue       # put them back on triage's queue
python slo/build.py                                              # after editing slo/slos.py
python grafana/observability.py                                  # after editing the dashboard's generator
python tools/rehearse.py triage-v2 . 9090 run.jsonl              # one scripted rehearsal (tools/rehearse.py)
docker compose down -v                                           # stop and delete the lab's data
```

Changing a port, the other switches and the optional real model are in
[`LAB.md`](LAB.md).

## How we work

- **Every change goes through a pull request,** reviewed against its
  checklist before it reaches `main` (one-person project: see *Team*).
- **One decision, one record** in [`docs/adr/`](docs/adr/): options,
  criteria, decision, consequences, and what it cost.
- **The commit history is graded.** Small commits, with messages that say
  what and why.
- **A runbook nobody has rehearsed is a guess.** Every runbook says when it
  was last run on the lab, with which switch, and what the rehearsal
  changed in it.
- **Every figure says where it came from:** the date, the lab's switches
  and level, and how long it was measured. A figure we could not measure
  is written as not measured.

## Layout

```
compose.yaml, Dockerfile   the lab: thirteen containers
lab/                       the platform's services and the simulated world
  retriage.py              ours: count and requeue the complaints triage gave up on
slo/slos.py                the objectives: the one file to edit (slo/build.py writes the rules)
grafana/observability.py   our dashboard, as code (writes grafana/dashboards/observability.json)
prometheus/, grafana/      generated rules and dashboards, and their settings
collector/, tempo/         lesson 2: the OpenTelemetry collector and the trace store
tools/                     the scripts the rehearsals were run and read with
data/                      the 8,000 complaints and where they come from
docs/
  slos.md                  objectives and error budgets, in words
  runbooks/                three runbooks, and why these three
  degradation.md           the levels of both platforms, and what each loses
  on-call-charter.md       who is woken, for what, and what happens after
  dashboard.md             the observability dashboard, row by row
  postmortems/             the incident of 2026-12-22
  chaos/                   experiment 001
  governance/              model card, data sheet, AI Act classification, gap analysis
  operating-model/         inventory, team, RACI, change workflow, quarterly review, maturity
  adr/                     decision records 0001 to 0004
  defence/                 the slides of the defence, as a PDF, and their source
LAB.md                     how to run, break and degrade the lab
```

## Keys

The lab needs no key: its LLM is a stand-in that costs nothing. If you point
it at a real model (`LAB.md`), the key goes in a `.env` file, which
`.gitignore` already excludes; copy `.env.example` to start one. **If a key
reaches GitHub, even for a minute, tell the teaching team at once** so it can
be revoked. Deleting the commit does not help: the key has already been
copied.

## Data

The complaints are from the CFPB's Consumer Complaint Database, in the public
domain; `data/README.md` says which export, how the sample was drawn, and what
was removed. Some letters still name real companies: never quote one in your
documents. The credit data is *South German Credit* (UCI, CC BY 4.0), described
in [`docs/governance/datasheet.md`](docs/governance/datasheet.md).

## Ownership

**No licence is granted for this repository.**
- **The template:** this README, the lab, the `docs/` templates and the folder
  structure remain the course author's intellectual property. Do not reuse
  them outside the course.
- **Your work:** what your group writes here belongs to your group.
