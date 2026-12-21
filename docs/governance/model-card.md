# Model card: `gbm-2026.11.0`, Norvane Finance's credit model

This card follows the nine sections of Mitchell et al., "Model Cards for
Model Reporting" (2019). It describes **one** model: the gradient-boosted
model that decides consumer-credit applications at Norvane Finance, the
course's fictional lender. The model that replaces it at degradation
level 3, `scorecard-2026.11.0`, is a different model and is **not** covered
here: its figures are in the first
[quarterly review](../operating-model/reviews/).

Every figure comes from one command, run on the credit lab (labs repository,
commit `4004141`) on **2026-12-21 21:03:31 UTC**; its full output is the appendix. The models
are trained with fixed seeds, so the same command gives the same figures on
any copy of the lab. Read every figure with the
[data sheet](datasheet.md): 1,000 applications from 1973 to 1975, with bad
risks oversampled.

## 1. Model details

| | |
|---|---|
| **Model** | `gbm-2026.11.0`: gradient-boosted decision trees (scikit-learn `HistGradientBoostingClassifier`, 200 iterations, learning rate 0.05, depth 3, seed 7), `lab/train.py` |
| **Built by, and when** | the credit lab's image build (`python -m lab.train`); version dated November 2026 |
| **Owner** | the credit model owner ([`team.md`](../operating-model/team.md)) |
| **Input** | the 20 answers of the application form (`FEATURES` in `lab/data.py`): 3 numbers (duration in months, amount, age) and 17 coded answers |
| **Output** | the probability that the loan is repaid, `p_good` |
| **How the output becomes a decision** | `lab/scorer.py`: **approve** at 0.65 or more, **decline** under 0.45, **refer** to a person in between |
| **How reasons are produced** | each answer is swapped for the typical answer of the applicants who repaid; the three swaps that raise the score most (by more than one point) are the reasons, quoted in the form's own words in the letter (`assess` in `lab/scorer.py`) |
| **Licence** | the data: CC BY 4.0 (UCI); the code: the labs repository's |
| **Questions** | to the credit model owner, through an issue in this repository |

## 2. Intended use

- **Intended use:** a first decision on a consumer-credit application at
  Norvane, from the form's 20 answers: approve, decline, or refer to a
  credit officer. This is an evaluation of creditworthiness of natural
  persons: a high-risk use under the AI Act, Annex III point 5(b)
  ([`classification.md`](classification.md)).
- **Intended users:** the `decider` service, which turns the score into a
  decision and a letter; the credit officers who review referrals; the
  nightly job that re-scores the loans already granted (`lab/batch.py`).
- **Out of scope:**
  - setting a price, a limit or a collection priority from the score;
  - any other system reading the score: a consumer nobody declared is how a
    change to this model breaks something elsewhere;
  - applicants unlike the training data: other countries, other decades,
    business loans, amounts outside 250 to 20,000;
  - a final refusal with no person involved, once the platform is at
    degradation level 2 or above;
  - **any real lending.** The model exists to teach.

## 3. Factors

The groups for which results are reported, and why these:

| Factor | Groups | Why it is reported |
|---|---|---|
| Age | 18-24, 25-34, 35-49, 50+ | age is an input of the model and is quoted in refusal letters; the Consumer Credit Directive (EU) 2023/2225, Article 6, forbids discrimination on the grounds of the Charter, age included |
| Personal status and sex | the form's four combined answers | also an input, also quoted in letters; sex is a ground of the same article |
| Foreign worker | yes, no | the nearest answer the form has to nationality or origin |

**What cannot be reported.** Results **by sex**: the data's coding merges
single men with non-single women in one answer (data sheet, section 2), so
no row of this card is "women" or "men". Results by ethnic origin, religion
or disability: the form does not ask, which is right, and it means this card
is silent on them.

**Other things that move the results:** the form's release (the model was
trained on a duration in months; a release that asks for years changes every
score), and the degradation level (at level 3 another model answers).

## 4. Metrics

| Metric | Why this one |
|---|---|
| **AUC, out of fold** | how well the score ranks applicants who repay above those who do not, with every application scored by a model that never saw it (5-fold cross-validation, the settings of `lab/train.py`) |
| **Approve / refer / decline shares** | what the platform actually does at its two thresholds; `approval-rate-in-band` watches the first in production |
| **Bad rate among the approved, out of fold** | the cost of a wrong approval: a loan that is not repaid, and a borrower in difficulty |
| **Share refused, by group** | the harm this card looks for: a group refused more often |
| **Refusals and referrals whose stated reasons quote a sensitive answer** | what a refused applicant reads in their own letter |

**Two AUCs, and which one we report.** `lab/train.py` records **0.826**,
measured on one draw of 200 held-out rows. The same model measured out of
fold on all 1,000 rows gives **0.787**. We report **0.787**: it uses every
row, and one draw of 200 can be lucky. Resampling the 1,000 rows 2,000 times
puts 95% of the out-of-fold AUCs between 0.756 and 0.816, so 0.826 is
outside what the data supports.

**No threshold was tuned for this card.** 0.65 and 0.45 are the lab's; why
they are what they are is not documented, which the
[gap analysis](gap-analysis.md) lists under Article 11.

## 5. Evaluation data

The same 1,000 applications the model is built from (South German Credit),
by 5-fold cross-validation: each application is scored by a model trained on
the other 800. There is **no independent evaluation set**, and none from
another period: the card says how the model does on the 1973-1975 sample,
and nothing about applicants of 2026.

The columns marked `*` in the tables are out of fold. The columns
`approved` and `refused` are the deployed model's own decisions on all
1,000 rows, 800 of which it was trained on: they show **what the platform
does** to the lab's applicants (who are drawn from these rows), not how well
it generalises.

## 6. Training data

800 of the 1,000 rows (a stratified split, seed 7). 700 good credits and 300
bad in the full sample: bad risks were oversampled, so the shares on this
card are those of the sample and not of a lender's portfolio. Everything
else is in the [data sheet](datasheet.md), and its last section lists the
five facts this card depends on.

## 7. Quantitative analyses

**Overall.**

| | |
|---|---|
| AUC, out of fold, 1,000 rows | **0.787** (95% of resamples: 0.756 to 0.816) |
| AUC, one holdout of 200 rows | 0.826 |
| Decisions on the 1,000 rows | approve 63.7%, refer 15.8%, decline 20.5% |
| Refusals and referrals that quote age, the sex-and-status answer, or foreign-worker status | **129 of 363 (35.5%)**: 81 quote age, 55 the sex-and-status answer (7 quote both), 0 foreign-worker status |

**By age.**

| Age | n | Bad rate in the data | AUC* | Approved* | Bad among approved* | Approved | Refused |
|---|---|---|---|---|---|---|---|
| 18-24 | 150 | 41.3% | 0.756 | 47.3% | 22.5% | **42.7%** | **32.7%** |
| 25-34 | 397 | 32.7% | 0.772 | 62.2% | 18.2% | 61.5% | 22.4% |
| 35-49 | 330 | 22.4% | 0.790 | 75.2% | 12.9% | **73.9%** | **12.7%** |
| 50+ | 123 | 27.6% | 0.804 | 71.5% | 14.8% | 69.1% | 20.3% |

**By personal status and sex.**

| Answer | n | Bad rate in the data | AUC* | Approved* | Bad among approved* | Approved | Refused |
|---|---|---|---|---|---|---|---|
| female, non-single, or male, single | 310 | 35.2% | 0.785 | 59.4% | 17.4% | 56.8% | 24.5% |
| female, single | 92 | 27.2% | 0.780 | 68.5% | 14.3% | 67.4% | 16.3% |
| male, divorced or separated | 50 | 40.0% | **0.665** | 50.0% | 28.0% | **44.0%** | **34.0%** |
| male, married or widowed | 548 | 26.6% | 0.794 | 69.7% | 15.2% | 68.8% | 17.7% |

**By foreign worker.**

| Answer | n | Bad rate in the data | AUC* | Approved* | Bad among approved* | Approved | Refused |
|---|---|---|---|---|---|---|---|
| no | 963 | 30.7% | 0.783 | 64.6% | 16.7% | 62.8% | 21.1% |
| yes | 37 | 10.8% | not computed (4 bad credits) | 86.5% | 6.2% | 86.5% | 5.4% |

**What the tables say.**

1. **An applicant under 25 is refused two and a half times as often as one
   aged 35 to 49:** 49 of 150 (32.7%) against 42 of 330 (12.7%). Resampling
   puts the gap between 12 and 29 points: it is not an accident of the
   sample.
2. **The model is weakest where it refuses most.** For divorced or
   separated men the AUC is 0.665 against 0.787 overall, and 28.0% of those
   it would approve do not repay. On 50 people this is uncertain, and it
   points the same way as the refusals.
3. **The reasons are the part an applicant sees.** In 129 letters of 363,
   the applicant reads their age or their sex and marital status as a
   reason.
4. **The foreign-worker row cannot be interpreted:** 37 people, 4 bad
   credits. The model approves them more, and the row is too small to say
   why.

## 8. Ethical considerations

- **A refusal that rests on age or on sex and marital status.** The model
  uses both as inputs and the letters quote them. Whether this is lawful
  needs an objective justification under the Consumer Credit Directive
  (Article 6), and Norvane has written none. This is decided in
  [ADR 0003](../adr/0003-sensitive-attributes.md), which measures on the lab
  what the model loses without them.
- **The gap by age may be made by the sample.** The under-25s' bad rate of
  41.3% comes from a sample in which bad credits were oversampled by an
  undocumented rule (data sheet, section 2). The model learns it as a fact
  about young borrowers; the card does not claim it is one.
- **Both mistakes hurt.** A wrong refusal denies credit to someone who would
  have repaid. A wrong approval puts someone in debt they cannot carry: the
  bad rate among the approved is a harm to the borrower before it is a loss
  to the lender.
- **A person can be asked.** A refused applicant has the right to an
  explanation, to human intervention and to contest the decision (GDPR
  Article 22(3); Directive (EU) 2023/2225, Article 18). The letters say so;
  the gap analysis notes that no channel exists behind the sentence.
- **Categories from 1973.** "Personal status and sex" encodes a view of
  households that a lender of 2026 would not put on a form.

## 9. Caveats and recommendations

- **Do not use it on real applicants.** One historical sample of 1,000,
  accepted credits only, no evaluation on any other population.
- **The thresholds are not calibrated to a real portfolio.** With bad risks
  oversampled, a `p_good` of 0.65 does not mean 65% of such applicants repay
  in the population.
- **Rerun the by-group tables every month**, on the decisions actually
  taken, not once on the training data
  ([review cadence](../operating-model/change-workflow.md)).
- **Watch the inputs, not only the approval rate.** A form release that
  changes a unit moves every score and passes the schema
  ([`change-workflow.md`](../operating-model/change-workflow.md)).
- **Card the scorecard too.** At level 3 it takes every decision, and it
  quotes the sex-and-status answer in 126 refusals and referrals against 55
  here (quarterly review).
- **This card expires** when the model, the thresholds, the form or the
  reason method changes: each is a change that reruns the command below.

## Appendix: the command and its output

Run from the credit lab's folder (`l03-governance` in the labs repository,
commit `4004141`), 2026-12-21 21:03:31 UTC:

```bash
docker compose run --rm --no-deps scorer python -m lab.card
```

```text
model gbm-2026.11.0: holdout AUC 0.826 on 200 rows; 5-fold AUC 0.787 on all 1000
production model on all rows: approve 63.7%, refer 15.8%, decline 20.5%
refusals and referrals citing age, sex or foreign-worker status: 129 of 363 (35.5%)
  ... citing age: 81
  ... citing personal_status_sex: 55
  ... citing foreign_worker: 0

by age  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
18-24                                       150  41.3%  0.756      47.3%      22.5%     42.7%    32.7%
25-34                                       397  32.7%  0.772      62.2%      18.2%     61.5%    22.4%
35-49                                       330  22.4%  0.790      75.2%      12.9%     73.9%    12.7%
50+                                         123  27.6%  0.804      71.5%      14.8%     69.1%    20.3%

by personal status and sex  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
female, non-single, or male, single         310  35.2%  0.785      59.4%      17.4%     56.8%    24.5%
female, single                               92  27.2%  0.780      68.5%      14.3%     67.4%    16.3%
male, divorced or separated                  50  40.0%  0.665      50.0%      28.0%     44.0%    34.0%
male, married or widowed                    548  26.6%  0.794      69.7%      15.2%     68.8%    17.7%

by foreign worker  (* = out-of-fold, each row scored by a model that never saw it)
group                                         n    bad   AUC*  approved*  bad|appr*  approved  refused
no                                          963  30.7%  0.783      64.6%      16.7%     62.8%    21.1%
yes                                          37  10.8%    nan      86.5%       6.2%     86.5%     5.4%
```

The intervals quoted in sections 4 and 7 come from resampling the 1,000
out-of-fold scores with replacement 2,000 times (seed 7), on the same day.
