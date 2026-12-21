# Inventory: every system at Norvane Finance that decides

The list of what can produce a decision, or reuses one, at Norvane Finance,
the course's fictional lender. It is **declared** here and then **checked
against what ran**: a list of the models a team trained is not a list of the
models that decide.

Kept by the AI risk and governance lead ([`team.md`](team.md)), reconciled
at every [quarterly review](reviews/). Last reconciled: **2026-12-21**.

## The inventory

| # | System | What decides | What it decides | Owner (a role) | How we found it |
|---|---|---|---|---|---|
| 1 | Complaint triage | a provider's language model (`claude-haiku-5-5` in real mode; a stand-in in the lab), with the prompt `v1` of `lab/triage.py` | which of six teams reads a complaint, and its `urgent` and `vulnerable` flags | complaints product owner; model owner: complaints model owner | declared; seen in what ran: `triage_outcomes_total{outcome="routed"}` on our dashboard |
| 2 | Complaint triage at degradation level 3 | **keyword rules** written by hand (`lab/rules.py`), no model | the same thing, when the LLM cannot be used | complaints model owner, **since this step**; nobody before | **found from what ran:** the outcome `rules` appears in `triage_outcomes_total` only while level 3 is on ([`degradation.md`](../degradation.md)) |
| 3 | Reply drafter | the same provider's model; a fixed template at level 2 | nothing about a person: a first draft that an agent edits and sends | complaints product owner | declared; `lab/drafter.py` |
| 4 | Credit decisions | `gbm-2026.11.0`, with the thresholds 0.65 and 0.45 of `lab/scorer.py` | approve, refer or decline a consumer-credit application | credit product owner; model owner: credit model owner | declared; [model card](../governance/model-card.md); the audit trail, below |
| 5 | Credit decisions at degradation level 3 | **`scorecard-2026.11.0`**, a logistic regression | the same decision, whenever level 3 is on | **nobody** | **found from what ran:** the audit trail's `model_version`, after our drill, below |
| 6 | Nightly re-scoring of the loan book | **whichever credit model is live** (`lab/batch.py` calls the scorer's `/score_batch`) | which loans already granted are now flagged at risk | credit model owner | found in the code, then in what ran: `book_at_risk_ratio` moved during our drill, below |
| 7 | Card-fraud holds (on paper: no lab runs it) | `fraud-2024.03`, gradient-boosted trees trained in March 2024 | which card payments are held until the customer is called | **nobody since June 2025** | the course's one-page description; no telemetry to check it against |
| 8 | Collections call order (on paper) | **the score of row 7**, read by the collections team | which overdue customers are called first | **nobody: no one agreed to this use** | an undeclared consumer, found by asking who reads the fraud score |
| 9 | Customer chatbot (on paper) | a provider's language model reading Norvane's product pages | nothing about a person: answers on products and fees | digital-channels product owner | declared; the course's one-page description |

**Nine rows where the teams would have listed two** (rows 1 and 4). Three
have no owner, and all three are of the same kind: something that decides
only some of the time (row 5), or that reads another system's output
(rows 6 and 8).

Not in the list, on purpose: the dispatch desk and the credit officers.
People decide there; they are in the [RACI](raci.md), not in an inventory
of systems.

## Class, dependencies and dates

| # | System | Class under the AI Act ([`classification.md`](../governance/classification.md)) | Depends on | External date |
|---|---|---|---|---|
| 1, 3 | Complaint triage and drafter | not high-risk; Article 50 if the drafter ever answered customers | the LLM provider; the routing table, owned by another team | `claude-haiku-5-5`: active, retirement "not sooner than October 7, 2027"; the provider gives "at least 60 days' notice" (Anthropic's model deprecations page, read 2026-12-21) |
| 2 | Keyword rules | not an AI system (rules written by hand, Article 3(1)); still a change when edited | the product names of the routing table | none |
| 4, 5 | Credit models | **high-risk**, Annex III point 5(b) | the application form's release (`form_version`); the training data ([data sheet](../governance/datasheet.md)) | high-risk rules apply from 2 December 2027 |
| 6 | Nightly re-scoring | part of the credit system: same class | the scorer, and the degradation level | none |
| 7 | Card-fraud model | not high-risk: fraud detection is excepted from Annex III 5(b); the GDPR applies | the data scientist who trained it, who left | none known: nobody tracks it |
| 8 | Collections call order | **to classify:** a fraud score reused to decide how a debtor is treated is a different purpose | row 7 | none |
| 9 | Chatbot | not high-risk; Article 50(1) applies since 2 August 2026 | its LLM provider | the provider's retirement date |

## Checked against what ran

**The drill.** On 2026-12-21, on the credit lab (labs repository commit
`4004141`, started at 21:03 UTC, no fault switched on), we moved the
platform to degradation level 3 at 21:24:08 UTC and back to level 1 at
21:30:08 UTC:

```bash
docker compose exec gateway python -m lab.faults level 3
docker compose exec gateway python -m lab.faults level 1
```

**The query**, at a `psql` prompt on the audit trail
(`docker compose exec postgres psql -U lab credit`), one minute after the
drill. The first statement prints when it was asked; the last counts the
scorecard's referrals whose reasons quote a sensitive answer.

```sql
SELECT now() AT TIME ZONE 'utc' AS asked_at_utc;
-- One row per model version that decided, with its shares and time span.
SELECT model_version, count(*),
       round(avg((decision = 'approve')::int), 3) AS approve,
       round(avg((decision = 'refer')::int), 3)   AS refer,
       round(avg((decision = 'decline')::int), 3) AS decline,
       min(recorded_at), max(recorded_at)
FROM decisions
GROUP BY 1
ORDER BY 1;
-- The scorecard's referrals, and how many cite the sex-and-status answer.
SELECT count(*) FILTER (WHERE reasons::text LIKE '%Personal status and sex%') AS citing_sex_status,
       count(*) FILTER (WHERE reasons::text LIKE '%Age (years)%') AS citing_age,
       count(*) AS referrals
FROM decisions
WHERE model_version = 'scorecard-2026.11.0' AND decision = 'refer';
```

**Its output, unchanged:**

```text
        asked_at_utc        
----------------------------
 2026-12-21 21:31:09.343249
(1 row)

    model_version    | count | approve | refer | decline |               min                |               max                
---------------------+-------+---------+-------+---------+----------------------------------+----------------------------------
 gbm-2026.11.0       |  2586 |   0.646 | 0.165 |   0.189 | 2026-12-21T21:03:09.714265+00:00 | 2026-12-21T21:31:09.206741+00:00
 scorecard-2026.11.0 |   699 |   0.645 | 0.355 |   0.000 | 2026-12-21T21:24:22.656026+00:00 | 2026-12-21T21:30:10.821909+00:00
(2 rows)

 citing_sex_status | citing_age | referrals 
-------------------+------------+-----------
                90 |          6 |       248
(1 row)
```

**What it shows.**

- **Two models decided in 28 minutes, and a list that said "`gbm`" was wrong
  for six of them.** 699 applications were decided by `scorecard-2026.11.0`,
  a model with no owner and no card.
- **Nothing alerted.** Over the six minutes the five-minute approval rate
  read between 0.628 and 0.665, inside its band of 0.55 to 0.71
  (`slo:approval_rate:ratio_rate5m`, sampled every 15 seconds); the
  objective `approval-rate-in-band` saw nothing. An objective that watches
  *how often* the platform approves cannot see *which model* is approving.
- **The scorecard's `decline` column is zero** because level 3 keeps level
  2's rule: a refusal goes to a person. Its 248 refusals became referrals,
  35.5% of its decisions against 16.5% for `gbm`: the drill doubled the
  work of the people who review. Its 451 approvals went out on their own.
- **90 of those 248 letters quote the applicant's sex and marital status**
  as a reason, 6 their age.

**Row 6, the consumer.** The nightly job ran once during the drill. The
share of the loan book it flags at risk (`book_at_risk_ratio`, read from
Prometheus on the credit lab) was 0 at every run before the drill and
**1.7% at the run of 21:28 UTC**: the same loans, scored that night by the
other model. Nobody changed the job; the level changed under it.

## How the inventory is kept true

1. **Declared:** a new system, model version, fallback or reuse of an
   output is added here by its product owner, in the pull request or change
   record that introduces it ([`change-workflow.md`](change-workflow.md)).
2. **Reconciled:** at each quarterly review the risk and governance lead
   reruns the query above, and the equivalent for the complaint platform
   (the outcomes of `triage_outcomes_total` and the `model` label of
   `llm_requests_total` over the quarter), and compares them with this list.
3. **A row with no owner is a finding**, and goes to the review with a
   decision to take, not a blank to fill.

What this method cannot find: a system that has not run yet (the scorecard,
before its first drill), and anything that leaves no trace in the telemetry
(rows 7 to 9). For those the inventory is only as good as the question
"who reads this output?", asked of every team at every review.
