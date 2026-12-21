# Team structure: who answers for Norvane's AI systems

Three steps of this project built objectives, dashboards, a model card and a
classification. None of them says **who answers** when one of those is wrong.
This page does: the four roles as Norvane Finance plays them, the line of
defence each sits in, how the platform team works with the two product
teams, and who in our group holds which role.

Roles are written as roles, never as people: a person leaves, and the
[inventory](inventory.md) must not then say "nobody" again.

## The four roles at Norvane

| Role | At Norvane | Answers for | Line of defence | Where this repository shows the work |
|---|---|---|---|---|
| **AI product owner** | two people, one per product: the **complaints product owner** and the **credit product owner** | what the system is for and what it may decide; approves releases and retirements | first | the intended purpose in [`classification.md`](../governance/classification.md); the release and retirement rows of [`raci.md`](raci.md) |
| **Model owner** | the **complaints model owner** (the prompts, the validator, the choice of the provider's model) and the **credit model owner** (`gbm`, and from this step the scorecard) | one model's quality over its whole life: its card, its figures by group, its retraining | first | [`model-card.md`](../governance/model-card.md), [`datasheet.md`](../governance/datasheet.md) |
| **AI platform and reliability engineer** | one **platform team** for both platforms, on call in rotation | what every model runs on: the queue, the gateway, the telemetry, the objectives and their alerts, the degradation levels | first, serving both product teams | [`slos.md`](../slos.md), [`runbooks/`](../runbooks/), [`on-call-charter.md`](../on-call-charter.md), [`dashboard.md`](../dashboard.md) |
| **AI risk and governance lead** | one person, beside risk management and compliance | Norvane's duties for every model: the classification, the gap analysis, the audit trail's rules, the approval of changes that can move a decision about a person | **second** | [`classification.md`](../governance/classification.md), [`gap-analysis.md`](../governance/gap-analysis.md), [`change-workflow.md`](change-workflow.md) |

Two more columns of the [RACI](raci.md) are not roles of the team and are
there because the law puts them there:

- **The management body** bears "the ultimate responsibility for managing
  the financial entity's ICT risk" (DORA, Regulation (EU) 2022/2554,
  Article 5(2)). It is informed of major incidents and of retirements.
- **Internal audit**, the **third line**, checks the first two. It holds the
  audit trail's anchors itself, so that it can verify the trail without
  trusting the people who run it (the first row of our gap analysis).

## The three lines, in one picture

```text
                        management body (answers for all of it)
   ┌──────────────────────────────┬──────────────────────────┬──────────────────┐
   │ FIRST LINE: takes the risk   │ SECOND LINE: checks it   │ THIRD LINE       │
   │ and manages it               │                          │ audits both      │
   │                              │                          │                  │
   │ complaints      credit       │ AI risk and governance   │ internal audit   │
   │ product owner   product owner│ lead, beside risk        │ (holds the audit │
   │ complaints      credit       │ management and           │ trail's anchors) │
   │ model owner     model owner  │ compliance               │                  │
   │ ───────────────────────────  │                          │                  │
   │ platform team (serves both)  │                          │                  │
   └──────────────────────────────┴──────────────────────────┴──────────────────┘
```

The lines come from the EBA's Guidelines on internal governance
(EBA/GL/2021/05, paragraphs 30 to 32). Norvane is a credit institution, so
the AI Act lets it meet most of the provider's quality management system
through this governance (Article 17(4)): this page is part of how Norvane
complies, not a description beside it.

**Why the second line is one person and not a committee.** A change that can
move a decision about a person needs the second line consulted before it
ships ([`change-workflow.md`](change-workflow.md)). If "risk" is a meeting,
every such change waits for the meeting, and teams learn to call their
changes configuration. One named lead, with a deputy, can answer in a day.

## How the platform team works with the two product teams

In Team Topologies' terms the complaints team and the credit team are
**stream-aligned** teams: each builds and runs its own product. The platform
team is a **platform** team: the two product teams are its customers.

| Interaction mode | When | What it covers here |
|---|---|---|
| **As a service** (the default) | every day, with no ticket | the queue and the gateway; the telemetry pipeline; `python slo/build.py`, which turns a product team's `slo/slos.py` into alerts and a dashboard; the degradation switch (`python -m lab.faults level <n>`); the audit trail |
| **Collaboration** (for a set time, with an end date) | a product team needs something the platform does not offer yet | a new indicator that needs a new metric; the first two weeks after a new kind of model; the post-mortem of an incident that crossed both teams |
| **Facilitating** | the risk and governance lead works this way with all three teams | the first model card and the first change record of a team are written together; the next ones are the team's own |

Two rules keep the platform from becoming the ticket queue of lecture 4's
anti-patterns:

1. **A product team changes its own objectives.** `slo/slos.py` is the
   product team's file; the platform team owns `slo/build.py`. Changing an
   objective is a pull request the product owner approves, not a request to
   the platform team.
2. **The platform team does not own the models.** It is on call for the
   platform's objectives (`triaged-in-time`, `gateway-available`,
   `drafts-fast`, `decisions-recorded`). Whether the decisions are still
   right (`routed-right`, the figures by group) belongs to the model owner,
   who is paged or ticketed for them.

## Our group

This project is done by one person, by the teacher's decision, so every role
is played by the same member:

| Role | Member | What was done in that role |
|---|---|---|
| Complaints product owner and credit product owner | Marouane Housni (@Marone1hooss) | chose the objectives ([ADR 0001](../adr/0001-slo-objectives.md)); signs the decision on sensitive attributes ([ADR 0003](../adr/0003-sensitive-attributes.md)) and the retirement ([ADR 0004](../adr/0004-scorecard.md)) |
| Model owners | Marouane Housni | the model card and the data sheet; the scorecard's first card, in the [quarterly review](reviews/) |
| Platform and reliability engineer | Marouane Housni | the runbooks and their rehearsals, the dashboard, the post-mortem, the chaos experiment, the telemetry decision ([ADR 0002](../adr/0002-telemetry.md)) |
| AI risk and governance lead | Marouane Housni | the classification, the gap analysis, this operating model, the quarterly review |

**What one person cannot do, said plainly.** The separation rule of
Regulation (EU) 2024/1774, Article 17(1)(b), asks that whoever approves a
change is not whoever made it. A one-person project cannot meet it: every
pull request here was opened and merged by the same account. What we did
instead, so that the habit is at least visible:

- every change arrived on its own branch through a pull request whose
  description says what changed, why, and how it was checked;
- each pull request was read again in full, as the approving role of the
  [RACI](raci.md), before it was merged;
- the documents assign every approval to a **role**, so the day the group
  has a second member the rule applies with no rewriting.

At Norvane itself this would be a finding, not an arrangement: the release
row of the RACI must have two different people in it.

## The two gaps we are closing

The inventory has two rows whose owner is "nobody". A name in a cell does
not close them; an owner with a first task does.

| Gap | Closed how | First task, and its date |
|---|---|---|
| **The level-3 scorecard has no model owner.** It decides about people whenever `gbm` is unavailable, and nobody has looked at it since it was trained | the **credit model owner** owns it, because both models come out of one training run (`lab/train.py`); the **credit product owner** is accountable for whether it stays | its first card, written for the [quarterly review](reviews/); then the decision of [ADR 0004](../adr/0004-scorecard.md) |
| **The card-fraud model `fraud-2024.03` has no owner since June 2025**, and the collections team reads its score without anyone having agreed to it | the **cards product owner** is accountable for it from this review on; the credit model owner's team lends a model owner until it is retired | list what collections reads and replace it; the retirement is decided at the first quarterly review |

Both are the *orphaned model* of lecture 4. The cure is the same twice: the
inventory finds it, the quarterly review decides, and a named role carries
the decision out.
