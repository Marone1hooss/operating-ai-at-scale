# 0003: Take age and the sex-and-status answer out of the credit model, and keep them to measure it

- **Status:** accepted
- **Date:** 2026-12-21
- **Author:** Marouane Housni
- **Lesson:** L03
- **Signed by:** the credit product owner. The retraining it requires is
  approved by the AI risk and governance lead and carried out by the credit
  model owner ([`raci.md`](../operating-model/raci.md), rows *release* and
  *retraining*).

## Context

Norvane's credit model, `gbm-2026.11.0`, receives the applicant's **age**
and the form's combined **"personal status and sex"** answer among its 20
inputs, and its refusal letters quote the answers that counted most.

From our [model card](../governance/model-card.md) (credit lab, labs
repository commit `4004141`, `python -m lab.card`, 2026-12-21 21:03 UTC,
the 1,000 applications of South German Credit):

- **129 of 363 refusals and referrals quote age or the sex-and-status
  answer** as a reason: 81 quote age, 55 the sex-and-status answer.
- **Under-25s are refused 32.7% of the time, applicants aged 35 to 49
  12.7%.**
- Divorced or separated men are approved 44.0% of the time against 63.7%
  overall, and the model ranks them worst (AUC 0.665).

Why it cannot stay undecided:

- The Consumer Credit Directive (EU) 2023/2225, Article 6, applied since
  20 November 2026, forbids discrimination against consumers "on any ground
  referred to in Article 21 of the Charter", which lists sex and age. A
  difference of treatment needs an objective justification, and Norvane has
  written none.
- A refused applicant is entitled to the real reasons (GDPR Article 15(1)(h)
  as read in *Dun & Bradstreet Austria*, C-203/22; Directive 2023/2225,
  Article 18). Today, for 81 of the 363 applicants refused or referred,
  one of those reasons reads "Age (years)" followed by their age.
- The [data sheet](../governance/datasheet.md) says the under-25s' bad rate
  in the sample (41.3%) may be produced by the way bad credits were
  oversampled. The model treats it as a fact about young people.

## Options considered

| Option | For | Against |
|---|---|---|
| **A. Change nothing** | no work; the model keeps every input | refusals rest on age and on sex and marital status, in writing, with no justification on file |
| **B. Keep them in the model, out of the reasons only** | one line of code; the letters look clean at once | the letter would no longer give the real reasons: the model still uses age, and the applicant is told something else. It hides the problem from the one person entitled to see it |
| **C. Drop them from the model** | the model cannot use what it does not receive; the letters change because the reasons change | other answers still carry age (proxies); a new model version, so every figure on the card is redone |
| **D. Constrain the model** (force equal approval rates by group, or a monotonic effect of age) | acts on the outcome, not only on the inputs | needs a rule saying *which* rates must be equal, on groups of 50 to 150 people in an oversampled sample; equal approval rates with unequal bad rates means approving more loans that are not repaid, a harm to the borrower |
| **E. Keep them for measurement only** | the by-group tables can still be computed, so discrimination through proxies stays visible | the form still asks for them, which must be explained to applicants and protected |
| **F. Monitor by group** | catches what a one-off decision misses, month after month | changes nothing by itself |

They are not exclusive: C acts on the model, E and F on what we can still
see afterwards.

## What it costs: measured on the lab

**How.** A copy of the credit lab's `lab/` folder, outside the labs
repository so that the published lab stays untouched, with the one line of
`lab/data.py` that defines `FEATURES` changed to leave the named answers
out. Inside the lab's own image (`oais-lab:l03`), for each variant:
`python -m lab.train` (retrains both models, same seeds), then
`python -m lab.card`. Run on 2026-12-21, 21:06 to 21:14 UTC. The retrained
models existed only in those throwaway containers: none was deployed, so no
decision was recorded under them and no version name was needed.

**The production model, `gbm`, on the 1,000 applications:**

| | Today | Without age | Without sex-and-status | **Without either** |
|---|---|---|---|---|
| AUC, out of fold | 0.787 | 0.790 | 0.791 | **0.797** |
| Approve / refer / decline | 63.7 / 15.8 / 20.5% | 64.3 / 15.3 / 20.4% | 64.4 / 15.3 / 20.3% | **64.2 / 15.7 / 20.1%** |
| Bad among the approved, out of fold | 16.2% | 16.1% | 16.0% | **15.9%** |
| Refusals and referrals quoting age | 81 | 0 | 77 | **0** |
| ... quoting the sex-and-status answer | 55 | **64** | 0 | **0** |
| Refused, age 18-24 | 32.7% | 27.3% | 31.3% | **29.3%** |
| Refused, age 35-49 | 12.7% | 14.5% | 12.1% | **13.0%** |
| Approved, age 18-24 | 42.7% | 48.7% | 43.3% | **46.0%** |
| Approved, divorced or separated men | 44.0% | 46.0% | 58.0% | **56.0%** |
| Decisions that change, of 1,000 | | 77 | 55 | **89** |

**What the figures say.**

1. **It costs no accuracy we can measure.** Without either answer the AUC
   is 0.797 against 0.787. Resampling the 1,000 applications 2,000 times,
   the difference lies between 0.000 and +0.020 in 95% of resamples: the
   model is not worse, and we do not claim it is better.
2. **Dropping one moves the reasons onto the other.** Without age, letters
   quoting the sex-and-status answer rise from 55 to 64. Only dropping both
   brings both to zero.
3. **The gap by age shrinks and does not close.** Under-25s are still
   refused 29.3% of the time against 13.0% at 35-49 (44 of 150 against 43 of
   330). Their other answers carry it, with their bad rate in this sample:
   6.0% of under-25s have been with their employer seven years or more
   against 39.4% at 35-49, and 16.0% have "all credits at this bank paid
   back duly" against 38.5% (the same 1,000 rows, counted the same day).
   Dropping the input is necessary and is not a proof of fair treatment.
4. **89 applicants in 1,000 get a different decision:** 30 are approved who
   were not (20 of them repaid), 25 are no longer approved (17 of them
   repaid). This is a new model, not an adjustment.

**The level-3 scorecard** is trained in the same run from the same
`FEATURES`, so it changes too: its refusals and referrals quoting the
sex-and-status answer go from 126 to 0, its AUC from 0.782 to 0.780, and
divorced or separated men go from 36.0% approved to 62.0%.

**What we did not measure.** Option D (no constraint was implemented:
choosing one is the decision this record would need, not an experiment of an
hour). The effect on loans actually repaid in the running lab: the variants
were not deployed, so `loans-repaid` never saw them. And anything on a
population other than these 1,000 applications of 1973 to 1975.

## Criteria

| Criterion | A. nothing | B. reasons only | **C + E + F** | D. constrain |
|---|---|---|---|---|
| What a refused applicant reads | age, sex and status (129 letters of 363) | something other than the real reason | never age, sex or status (0 of 358) | depends on the constraint |
| The letter states the real reasons | yes | **no** | yes | yes |
| Accuracy (AUC out of fold; bad among approved) | 0.787; 16.2% | unchanged | 0.797; 15.9% | not measured; lower by construction if rates are forced equal |
| Can discrimination through proxies still be seen | yes | yes | yes, because of E and F | yes |
| A justification Norvane can write and defend | none | none | "the model does not receive age or sex; the remaining gap is measured monthly, by group" | "we chose which groups must be approved equally" |
| Work | none | one line | a retraining, a release, a new card; one monitoring table | a method to choose, then all of the above |

B loses on the second row alone. A loses on the first and the fifth. D is
not ruled out for ever: it is ruled out **now**, because nothing in this
sample can tell us which rates should be equal.

## Decision

**C, E and F together.** Age and the "personal status and sex" answer are
removed from the inputs of both credit models. Both stay in the application
record for measurement only: the scorer does not receive them, and they are
used for one purpose, the by-group tables of the model card, rerun every
month on the decisions actually taken.

In practice:

1. `FEATURES` in `lab/data.py` leaves out `age` and `personal_status_sex`;
   the models are retrained and released as `gbm-2026.12.0` and
   `scorecard-2026.12.0`, so that the audit trail never shows two different
   models under one name.
2. The release goes through the **normal lane** of the
   [change workflow](../operating-model/change-workflow.md): it moves
   decisions about people (89 in 1,000).
3. The form keeps asking for age, which the lender needs anyway to check
   that the applicant is an adult. It tells the applicant that the
   sex-and-status answer is not used to decide, and why it is asked.
4. The model card is rewritten for the new version, with its by-group
   tables; the card for `gbm-2026.11.0` is kept as the record of what
   decided until then.
5. At each 30-day review the refusal rate by age band is compared with the
   range measured here. For under-25s, 95% of resamples lie between 22% and
   38%: outside it, the review opens a ticket for the credit model owner.

## Consequences

**Easier.**
- No letter states age or sex and marital status as a reason. The
  explanation an applicant receives is one Norvane can stand behind.
- The same change fixes the scorecard's larger problem (126 letters), for
  as long as the scorecard exists ([ADR 0004](0004-scorecard.md)).
- Four rows of the [gap analysis](../governance/gap-analysis.md) can now be
  closed: data governance, accuracy by group, the impact assessment and the
  letters all waited for this decision.

**Harder.**
- **A gap by age remains** (29.3% against 13.0%), and it is now carried by
  answers nobody would call sensitive. Norvane owes a written justification
  for it, or a further decision. This record does not close the question:
  it makes it measurable.
- Norvane keeps two answers it does not use to decide. They need a stated
  purpose, restricted and logged access, and erasure with the rest of the
  record: the conditions the AI Act's Article 4a sets for special
  categories used to detect bias, applied here to data that is not special.
- A model cannot be audited for discrimination on a ground the form never
  asks. Sex alone still cannot be measured (the data merges it with marital
  status): the next form should ask for what monitoring needs and nothing
  else.

**To watch.**
- The refusal rate by age band and by the sex-and-status answer, monthly.
- The reasons quoted in letters: a new most-quoted answer may be a proxy
  (duration of employment for age, for example).
- `approval-rate-in-band` on the day of the release: approval moves from
  63.7% to 64.2% on the 1,000 applications, well inside the band of 55% to
  71%, so the alert should stay quiet. If it does not, the release is rolled
  back before anyone asks why.
