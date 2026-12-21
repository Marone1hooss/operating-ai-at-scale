# Quarterly portfolio review: 21 December 2026

Norvane Finance's first quarterly review of its AI systems. Every row of the
[inventory](../inventory.md) is on the sheet, with the evidence we measured
or can point to, and **every row ends with a decision**: keep, improve,
retrain, replace or retire. Retirement was considered on every row; the
last column says why it was or was not chosen.

Held by the AI risk and governance lead. Each decision is signed by the
product owner of its row ([`raci.md`](../raci.md)).

## The sheet

| # | System | Model and version | Owner | Class | SLOs and budget | Incidents this quarter | Last validation | Card | External dates | **Decision** | Why, and was retirement considered |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Complaint triage | provider's LLM, `claude-haiku-5-5` in real mode; prompt `v1` | complaints product owner; complaints model owner | not high-risk | nine objectives in [`slos.md`](../../slos.md), read on the dashboard *Complaint platform: SLOs* | the prompt release I1, handled by [`runbooks/triage-v2.md`](../../runbooks/triage-v2.md) | never: nobody has measured the prompt on a labelled set | none | provider: active, retirement "not sooner than October 7, 2027" (read 2026-12-21) | **keep** | Retiring it sends every complaint to the dispatch desk (level 4), which [`degradation.md`](../../degradation.md) shows the desk cannot absorb. **Actions:** the provider's date on the calendar, the migration tested one quarter before; a labelled set of 200 complaints to validate any new prompt or model version |
| 2 | Complaint triage at level 3 | keyword rules, `lab/rules.py` | complaints model owner (since this review) | not an AI system | the same objectives; `routed-right` is the one that shows its cost | none | at each degradation rehearsal | none needed; described in `degradation.md` | none | **keep** | It is what stands between an LLM outage and level 4. Retirement would remove the only fallback that still routes. **Action:** the rules are checked against the routing table whenever either changes (change workflow, normal lane) |
| 3 | Reply drafter | the same LLM; a fixed template at level 2 | complaints product owner | not high-risk; Article 50 if it ever answered customers | `drafts-fast` | none | none | none | as row 1 | **keep** | An agent edits every draft, so it decides nothing about a person. Retirement considered and rejected: no harm found, and the template already covers its absence |
| 4 | Credit decisions | `gbm-2026.11.0` | credit product owner; credit model owner | **high-risk**, Annex III 5(b) | seven objectives on *Credit platform: SLOs*; `approval-rate-in-band` paged during our form-v2 run | the form release, rerun on 2026-12-21 ([`change-workflow.md`](../change-workflow.md)): 1,473 decisions on a wrong input | 2026-12-21, by cross-validation ([model card](../../governance/model-card.md)) | 2026-12-21 | high-risk rules from 2 December 2027 | **improve** | 129 of 363 refusals and referrals quote age or sex and marital status. [ADR 0003](../../adr/0003-sensitive-attributes.md): retrain without both, release as `gbm-2026.12.0`. Retirement not chosen: it is the only owned and carded credit model |
| 5 | Credit decisions at level 3 | `scorecard-2026.11.0` | **nobody** | high-risk, as row 4 | none of its own: it decided 699 applications in our drill and no objective saw it | none recorded, which is the finding | **never before today** | **none before today**; its figures are below | as row 4 | **retire** | [ADR 0004](../../adr/0004-scorecard.md). As accurate as `gbm` and different from it for 215 applicants in 1,000; unowned; quotes sex and marital status in 126 letters. Retraining it was the alternative and is argued in the ADR |
| 6 | Nightly re-scoring | whichever credit model is live | credit model owner | part of the credit system | `batch-on-time` | none | none | none | none | **improve** (follows row 5) | It flagged 1.7% of the book at risk during our drill only because the scorecard was live that night. Once the scorecard is retired it can only read `gbm`. **Action:** each run records the `model_version` that scored it. Retirement not chosen: the risk team reads its result |
| 7 | Card-fraud holds (on paper) | `fraud-2024.03` | **nobody since June 2025** | not high-risk (fraud exception); GDPR applies | none | unknown: nobody watches it | March 2024, by someone who has left | none | none tracked | **retire**, after row 8 is replaced | 18 months without an owner, with no card and no validation; it cannot be retrained by anyone here. The cards product owner is accountable from today and owns the plan: a replacement model with an owner, or the card network's own fraud screening. Keeping it was considered: nobody could say what it does today |
| 8 | Collections call order (on paper) | reads row 7's score | **nobody agreed to it** | **to classify** | none | none | none | none | none | **replace** | A fraud score was never built to rank debtors, and this use was never assessed. Collections needs a rule it owns (days overdue, amount) before row 7 is switched off. To the collections lead and the risk and governance lead, this quarter |
| 9 | Customer chatbot (on paper) | provider's LLM | digital-channels product owner | not high-risk; Article 50(1) | none reported to this review | none reported | none reported | none | its provider's retirement date | **keep** | It tells users they are talking to an AI and decides nothing about them. **Action:** its owner brings the provider's date and one quality measure to the next review; "none reported" twice running becomes a finding |

**Decisions, counted:** 4 keep, 2 improve, 2 retire, 1 replace. Three rows
arrived with no owner (5, 7, 8); all three leave with a named role and a
decision.

## The scorecard, carded for the first time

Run from the credit lab's folder (`l03-governance`, labs repository commit
`4004141`), 2026-12-21 21:04:02 UTC:

```bash
docker compose run --rm --no-deps scorer python -m lab.card --model scorecard
```

```text
model scorecard-2026.11.0: holdout AUC 0.81 on 200 rows; 5-fold AUC 0.782 on all 1000
level-3 scorecard on all rows: approve 63.6%, refer 17.4%, decline 19.0%
refusals and referrals citing age, sex or foreign-worker status: 131 of 364 (36.0%)
  ... citing age: 6
  ... citing personal_status_sex: 126
  ... citing foreign_worker: 0

by age  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
18-24                                       150  41.3%  0.731      50.0%      25.3%     46.7%    30.7%
25-34                                       397  32.7%  0.766      60.2%      17.6%     59.4%    21.4%
35-49                                       330  22.4%  0.808      71.8%      11.8%     72.7%    10.6%
50+                                         123  27.6%  0.774      74.0%      14.3%     73.2%    19.5%

by personal status and sex  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
female, non-single, or male, single         310  35.2%  0.794      56.8%      15.9%     56.1%    24.8%
female, single                               92  27.2%  0.660      70.7%      20.0%     73.9%     8.7%
male, divorced or separated                  50  40.0%  0.707      58.0%      31.0%     36.0%    32.0%
male, married or widowed                    548  26.6%  0.792      67.9%      14.0%     68.6%    16.2%

by foreign worker  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
no                                          963  30.7%  0.777      62.9%      16.3%     62.6%    19.6%
yes                                          37  10.8%    nan      97.3%       8.3%     89.2%     2.7%
```

**Beside `gbm`** (our [model card](../../governance/model-card.md), same
day, same 1,000 applications):

| | `gbm-2026.11.0`, the main model | `scorecard-2026.11.0`, at level 3 |
|---|---|---|
| AUC, each application scored by a model that never saw it | 0.787 | 0.782 |
| AUC on the one holdout of 200 rows | 0.826 | 0.810 |
| Approve / refer / decline | 63.7 / 15.8 / 20.5% | 63.6 / 17.4 / 19.0% |
| Refusals and referrals quoting age | 81 | 6 |
| ... quoting the sex-and-status answer | 55 | **126** |
| Approved: men, divorced or separated (50 applicants) | 44.0% | **36.0%** |
| Refused: under 25 / 35 to 49 | 32.7% / 12.7% | 30.7% / 10.6% |
| AUC, single women (92 applicants) | 0.780 | **0.660** |
| **Same decision as the other model** | | **78.5%** of the 1,000 applications |

**How we read it.**

1. **The two models are as accurate as each other** and approve as often.
   Nothing on the SLO dashboard could tell them apart, and in our drill
   nothing did.
2. **They disagree on 215 applicants in 1,000.** Where only one of them
   would approve, about a third of those applicants did not repay,
   whichever model it was (18 of 57 for the scorecard alone, 22 of 69 for
   `gbm` alone, on out-of-fold scores): neither is right more often. What
   changes is *who*: the outcome of an application depends on whether the
   main model happened to be down that hour.
3. **The scorecard leans on the answer we most want out of the model.** It
   quotes sex and marital status in 126 refusals and referrals, more than
   twice `gbm`'s 55, and approves divorced or separated men at 36.0%.
4. **In the drill it was no hypothesis:** 699 decisions in six minutes, 90
   letters quoting sex and marital status
   ([inventory](../inventory.md)).

## What the review changes

| Action | Role | By |
|---|---|---|
| Carry out ADR 0003: retrain both credit models without age and the sex-and-status answer, new card | credit model owner; approved by the risk and governance lead | 31 January 2027 |
| Carry out ADR 0004: retire the scorecard, update the degradation levels and the runbook for the main model being down | platform engineer and credit model owner; signed by the credit product owner | 31 January 2027 |
| Have a person review the decisions taken under a faulty release (the 1,473 of our form-v2 run), and write that step into the credit platform's runbook | credit product owner | 15 January 2027 |
| Name what collections reads instead of the fraud score, then switch `fraud-2024.03` off | cards product owner, collections lead | next review |
| Put `claude-haiku-5-5`'s retirement date in the complaints team's calendar; test the migration one quarter before | complaints model owner | 31 January 2027 |
| Record the `model_version` of each nightly re-scoring run | platform engineer | 28 February 2027 |
| Copy the audit trail's head every hour to storage held by internal audit (gap analysis, logs row) | platform engineer; internal audit | 28 February 2027 |

## Next review

**22 March 2027.** It opens with this table: an action that is still open
is read first, and a row that still has "none reported" is a finding. The
query of the [inventory](../inventory.md) is rerun before the meeting, and
the list is corrected from what it returns.
