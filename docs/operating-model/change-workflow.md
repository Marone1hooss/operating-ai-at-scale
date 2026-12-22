# The change workflow

Both of Norvane's incidents were changes that nobody treated as changes: a
prompt (complaint platform, incident I1) and a web form (credit platform).
Neither was code, both went out with their author's approval only, and both
were caught by an alert instead of by a question asked before the release.

This page says what counts as a change, which lane it takes, who approves in
each lane, and reruns both incidents through the workflow with the change
record that would have been required.

## What is a change

Anything that can alter what a system decides, or whether it can decide:

- a model, or a new model version from a provider;
- **a prompt** (`PROMPTS` in `lab/triage.py`);
- **a form or a schema**, anything that feeds the model;
- **a threshold** (the credit scorer's 0.65 and 0.45), a routing table, a
  rule used at a degradation level;
- a letter or reply template sent to a customer;
- an objective in `slo/slos.py` (it changes who is woken, and when).

"It is only configuration" is not a category. If it is in the list, it is a
change.

## Every change goes through six verbs

DORA asks that every change is "recorded, tested, assessed, approved,
implemented and verified in a controlled manner" (Regulation (EU)
2022/2554, Article 9(4)(e)). Here each verb has one place where it happens:

| Verb | Where it happens here |
|---|---|
| **Recorded** | a pull request, or a change record (template below) when the change is not in a repository; it says what changes, why, and the expected outcome |
| **Tested** | the checks named in the record, run before approval: against the data the model was built on, and against what consumes its output |
| **Assessed** | the two questions below choose the lane |
| **Approved** | by the accountable role of the [RACI](raci.md) row, **never the author** |
| **Implemented** | with the previous version kept and one command to go back to it |
| **Verified** | the objective named in the record, watched for the first hour; then the [review cadence](#after-the-release-the-review-cadence): 24 hours, 7 days, 30 days |

## What decides the lane

Two questions, asked of every change when it is recorded:

1. **Can it move a decision about a person, or a legal deadline?** (Who is
   refused credit; which team reads a complaint and how fast.)
2. **Can it be undone in one step, in under five minutes, with nothing left
   to repair?**

| Lane | When | Who approves | Before or after |
|---|---|---|---|
| **Standard** | question 1 is **no** and question 2 is **yes**, and the kind of change is on the pre-approved list | pre-approved once, per kind of change, by the product owner; each instance needs a second reader on the pull request, any engineer of the team | before |
| **Normal** | question 1 is **yes**, or question 2 is **no** | the product owner; the risk and governance lead is consulted when a decision about a person can move, the platform engineer on which objectives can move | before |
| **Emergency** | harm is happening now and the change stops it | the engineer on call decides and acts alone | **after**: recorded at once in the incident channel, approved or reversed by the product owner within one business day |

The emergency lane keeps all six verbs and changes their order: implemented,
verified, recorded, then tested, assessed and approved afterwards. This is
what Regulation (EU) 2024/1774 means by emergency changes that are
"documented, re-evaluated, assessed and approved after their
implementation" (Article 17(1)(g)).

**The pre-approved list of standard changes** (short on purpose):

- a dashboard panel, a runbook, a document;
- a new alert that only opens a ticket;
- a reply template's wording, when no legal sentence is touched.

**What is never standard:** a prompt, a model version, a form field, a
threshold, an objective that pages, the routing table. Each can move a
decision about a person or a legal deadline.

**What is pre-approved as an emergency change** (the engineer on call needs
nobody's permission, [`on-call-charter.md`](../on-call-charter.md)):

- going back to the previous version of anything released in the last
  seven days;
- moving a platform down to a degradation level that
  [`degradation.md`](../degradation.md) leaves to the engineer on call.
  Since 2026-12-22 that no longer includes the complaint platform's
  level 3: it puts the keyword rules in charge of routing, and the
  [post-mortem of that day](../postmortems/2026-12-22-provider-overload.md)
  measured what that costs. The complaints product owner decides it.

Moving back **up** to level 1 is not an emergency: it follows the runbook's
exit conditions.

## Incident I1, complaint platform: triage prompt v2

What happened: the prompt's author adopted the product names the regulator
introduced in August 2023. The routing table, owned by another team, still
uses the 2017 names. The validator accepted every answer (it checks the
answer against the prompt's own list), and complaints about the renamed
products reached no team.

| Verb | As it happened | Through the workflow |
|---|---|---|
| Recorded | nothing written | "triage prompt v2: adopt the regulator's 2023 category names; expected outcome: same teams, new names in reports" |
| Tested | on the prompt alone: the LLM returns valid answers | **against the consumer of the output:** every product name of the new prompt looked up in the routing table. Renamed products find no team: the test fails in seconds |
| Assessed | not assessed | question 1 is yes (which team reads a complaint, and its legal deadline): **normal lane** |
| Approved | by its author | by the complaints product owner; platform engineer consulted: `reached-a-team` and `desk-queue-short` can move |
| Implemented | switched on for all traffic | with prompt v1 kept; rollback is one command |
| Verified | by a page | `reached-a-team` named in the record and watched for the first hour; the page becomes a planned check with a rollback already agreed |

The change record that would have been required:

| Field | Triage prompt v2 |
|---|---|
| What changes, and why | the triage prompt lists the regulator's 2023 product names instead of the 2017 ones, so that reports use the current names |
| Expected outcome | every complaint still reaches one of the six teams; `reached-a-team` stays at 100% |
| Lane, and the risk assessment that chose it | **normal**: it can change which team receives a complaint, so it can move a legal deadline; undone in one step |
| Tests run | each product name in the new prompt resolves to a team in the routing table; 200 past complaints triaged with v1 and v2 reach the same team |
| Approved by (never the author) | complaints product owner; platform engineer consulted on the objectives |
| Fall-back | prompt v1, one command: `python -m lab.faults off triage-v2` on the lab; who may run it: the engineer on call, without asking |
| Verified by | `reached-a-team` and the dispatch desk's queue, first hour; then `routed-right` at the 7-day review, when the teams' verdicts have arrived |

What our own rehearsal of this incident measured, and what was left to
repair after the rollback, is in the runbook
[`triage-v2.md`](../runbooks/triage-v2.md).

## The credit platform's incident: form v2

What happened: a release of the web form asked for the loan duration in
years. The model was trained on months. The form's schema accepts a
duration from 1 to 120 (`lab/form.py`), so a 2 passes and nothing was
refused; applicants for a 24-month loan were scored as if they had asked
for a 2-month one.

| Verb | As it happened | Through the workflow |
|---|---|---|
| Recorded | nothing written; the web team did not know the form feeds a model | "application form 2026.12: duration asked in years, clearer for applicants; expected outcome: approval rate unchanged" |
| Tested | the form submits and the schema accepts it | **against the training data:** the durations the new form sends, beside the 4 to 72 months of the data sheet. A mean near 2 is outside anything the model has seen |
| Assessed | not assessed | question 1 is yes (who is refused): **normal lane**, second line consulted |
| Approved | by the web team | by the credit product owner; risk and governance consulted; credit model owner consulted on the model's inputs |
| Implemented | for every applicant at once | with the previous form version kept; rollback is one switch |
| Verified | by a page | the approval-rate band named in the record, first hour; `form_version` is in every audit record, so the decisions taken under the new form can be listed and reviewed |

The change record that would have been required:

| Field | Application form 2026.12 |
|---|---|
| What changes, and why | the form asks for the loan duration in years instead of months; applicants think in years |
| Expected outcome | approval, referral and refusal rates unchanged; the model receives months, converted by the form |
| Lane, and the risk assessment that chose it | **normal**: an input of a high-risk model changes, so decisions about people can move; this is the *data-source change* row of the RACI |
| Tests run | the distribution of each numeric answer from the new form against the training data (the data sheet's ranges); 100 past applications re-entered through the new form give the same decisions |
| Approved by (never the author) | credit product owner; risk and governance lead and credit model owner consulted |
| Fall-back | form 2026.11, one switch (`python -m lab.faults off form-v2` on the lab); the decisions recorded under 2026.12 are found by `form_version` in the audit trail and reviewed by a person |
| Verified by | `approval-rate-in-band`, first hour; refer rate and approval by age band at the 7-day review; defaults only months later |

### Our own run of this incident

On the credit lab (labs repository commit `4004141`), 2026-12-21, level 1,
no other fault. The lab had been running for 29 minutes, so the alerts'
long windows were not full and the pages below come earlier than on a lab
that has run for hours.

| UTC | What happened | Where it is read |
|---|---|---|
| 21:32:08 | the release: `python -m lab.faults on form-v2` | |
| 21:33:53 | the five-minute approval rate leaves its band (0.72; band 0.55 to 0.71), 1 minute 45 seconds after the release | `slo:approval_rate:ratio_rate5m`, sampled every 15 seconds |
| 21:35:38 | first page on `approval-rate-in-band` (burn rate 6), 3 minutes 30 seconds after the release | Prometheus, `/api/v1/alerts` |
| 21:38:38 | the fast page (burn rate 14.4), 6 minutes 30 seconds after the release | the same |
| 21:37:23 | the approval rate peaks at 0.846 | |
| 21:44:38 | the rollback: `python -m lab.faults off form-v2` | |

Nothing failed: `valid-applications` stayed at zero errors throughout,
because the schema accepted every application. The business outcome
followed five minutes behind, the time a loan takes to mature in the lab:
the share of matured loans not repaid (`loans-repaid`, five-minute window)
went from 9% at the release to 18% at 21:46, above that objective's 15%
budget. It is a lagging signal and only opens a ticket; by the time it
moved, the cause had been paging for several minutes.

**What the rollback does not repair.** Every applicant decided under the new
form holds a decision made on a wrong input. The audit trail lists them, by
`form_version` (asked at 21:44:09 UTC, at the `psql` prompt of the credit
lab):

```sql
SELECT form_version, count(*),
       round(avg((decision = 'approve')::int), 3) AS approve,
       round(avg((decision = 'refer')::int), 3)   AS refer,
       round(avg((decision = 'decline')::int), 3) AS decline,
       round(avg((features->>'duration')::numeric), 1) AS mean_duration,
       min(recorded_at), max(recorded_at)
FROM decisions
GROUP BY 1 ORDER BY 1;
```

```text
 form_version | count | approve | refer | decline | mean_duration |               min                |               max
--------------+-------+---------+-------+---------+---------------+----------------------------------+----------------------------------
 2026.11      |  3408 |   0.644 | 0.204 |   0.152 |          20.8 | 2026-12-21T21:03:09.714265+00:00 | 2026-12-21T21:32:09.079796+00:00
 2026.12      |  1473 |   0.832 | 0.096 |   0.072 |           2.0 | 2026-12-21T21:32:10.691733+00:00 | 2026-12-21T21:44:09.558151+00:00
```

In twelve minutes, **1,473 applications were decided on a duration read as
2.0 months instead of about 21**, and 83.2% were approved against 64.4%
before: roughly 280 loans granted that the model would not have granted on
the real answer. The alert told us *that* who is approved had changed; the
trail's `form_version` told us *which release*, and gives the list of
decisions a person now has to look at again. That review is the credit
product owner's to order, and is not in any runbook yet: it is the first
action we would take from this run.

## What the workflow would and would not have changed

In both incidents the test that fails is cheap, and nobody ran it because
nobody had written down what the change was for and what reads its output.
The workflow does not make the author more careful; it makes a second
person ask "what consumes this?" before the release.

It would **not** have removed the need for the alerts. A change that passes
its tests can still be wrong in production, which is why the last verb names
an objective to watch, and why the review cadence below looks again at
24 hours, 7 days and 30 days.

## After the release: the review cadence

A change that was approved can still turn out wrong, and some of what goes
wrong cannot be seen on the day. Each review asks only the question its
evidence can answer by then.

| When | Asks | Complaint platform | Credit platform | Who holds it |
|---|---|---|---|---|
| **24 hours** | does it run as designed? | the nine objectives and their burn rates on [the dashboard](../dashboard.md); the first traces of the new version | `decisions-in-time`, `valid-applications`, `decisions-recorded`; which `model_version` and `form_version` decided, from the audit trail | platform engineer |
| **7 days** | do the first outcomes agree? | `routed-right`: the teams' verdicts arrive half a day to two days after triage | proxies only: the approval band, the refer rate, the reviewers' overturn rate. No loan has had time to default | model owner |
| **30 days** | is it doing what it was for? | error budget spent, deadlines missed, cost per complaint | approvals and refusals by age band and by the sex-and-status answer (the model card's tables, rerun); the reasons cited in letters | product owner, risk and governance lead present |
| **Quarterly** | should each model still exist, as it is? | every row of the [inventory](inventory.md), on one sheet: [`reviews/`](reviews/) | the same sheet | risk and governance lead; decisions signed by each product owner |

Switching a platform to a degradation level that puts **another model in
charge** (the credit platform's level 3) counts as a launch of that model:
its 24-hour review is owed. Nobody held one for the scorecard, which is how
it reached the quarterly review with no card and no owner.
