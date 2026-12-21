# Data sheet: South German Credit

The data Norvane Finance's credit model `gbm-2026.11.0` and its fallback
`scorecard-2026.11.0` were trained on. Written in the seven groups of
questions of Gebru et al., "Datasheets for Datasets" (2021).

**Where each answer comes from.** Two sources only, as the course asks:

- **UCI** — the dataset's record in the UCI Machine Learning Repository,
  <https://archive.ics.uci.edu/dataset/573/south+german+credit>, read on
  2026-12-21;
- **lab** — the credit lab's `data/README.md`, `data/codetable.txt` and
  `lab/data.py`, in the labs repository at commit `4004141`.

Figures marked **counted** were counted on the data file itself
(`data/SouthGermanCredit.asc`) on 2026-12-21. Where neither source answers a
question, the answer is **not documented**, followed by what knowing it
would change.

## 1. Motivation

| Question | Answer |
|---|---|
| For what purpose was the dataset created? | **Not documented** as a purpose. UCI says what it corrects: the older *Statlog (German Credit Data)* "suffers from severe errors in the coding information and does not come with any background information", and this dataset provides "a correction and some background information". The rows themselves are "actual credits" of a bank (lab, quoting UCI), so they were first recorded to run loans, not to train a model. **What knowing it would change:** whether the fields were chosen to predict default, or are simply what a 1970s credit file happened to hold. |
| Who created it, and on behalf of whom? | UCI names no creator on the record; it refers to "Groemping (2019)" for the correction. The bank the credits come from is **not documented**. **What it would change:** we cannot ask the source how a field was collected, or check a row. |
| Who funded it? | **Not documented.** It would tell us whether anyone had an interest in how the sample was drawn. |

## 2. Composition

| Question | Answer |
|---|---|
| What does one row represent? | One consumer credit granted by a bank, and whether "the credit contract [has] been complied with (good) or not (bad)" (UCI, variable `kredit`). |
| How many rows, and of what kind? | **1,000** rows, 20 answers and the outcome: **700 good, 300 bad** (UCI; counted). 3 answers are numbers (duration in months, amount, age), 17 are codes. |
| Is it a sample, and of what? | A sample: "Stratified sample from actual credits with bad credits heavily oversampled" (lab, quoting UCI). The strata, the size of the population and the real share of bad credits are **not documented**. **What it would change:** the 30% bad rate is the sample's, so no default rate, approval rate or expected loss computed on this data describes a real portfolio; with the sampling weights we could correct them. |
| Who is in it? | **Only people the bank accepted.** Every row is an "actual credit": refused applicants are absent. A model trained on it learns to tell good from bad among the accepted, and is then used on everyone who applies. |
| When is it from? | "Data from 1973 to 1975" (lab, quoting UCI): fifty years before the model was trained. |
| Is anything missing? | No missing value (UCI: "Has Missing Values? No"; counted: none). Missing in another sense: the amount is the "result of monotonic transformation; actual data and type of transformation unknown" (UCI), and for the number of credits "the original data values are not available" (UCI). |
| Does it identify sub-populations? | Yes, three fields do, and the model card reports on each. **Age**: 19 to 75 years, median 33 (counted); 150 rows under 25, 23 rows aged 65 or more. **Personal status and sex**, one combined code: 50 / 310 / 548 / 92 rows for its four values (counted). **Foreign worker**: 37 yes, 963 no (counted). |
| Can sex be recovered? | **No.** "Sex cannot be recovered from the variable, because male singles and female non-singles are coded with the same code (2); female widows cannot be easily classified, because the code table does not list them in any of the female categories" (UCI). 310 of the 1,000 rows carry code 2. **There can be no result by sex**, on this data, for any model. |
| Does it contain sensitive data? | No GDPR special category (Article 9(1)). It holds **age and sex-with-marital-status**, both grounds of Article 21 of the Charter, which the Consumer Credit Directive applies to credit (Article 6), and a **foreign-worker** flag, a proxy for nationality, which the same article names directly. |
| Does it identify people? | No name, address or identifier. Whether a row could be re-identified from the bank's own files is **not documented**; after fifty years, and with a transformed amount, we judge the risk low. |
| Errors, noise, redundancy? | The predecessor's coding was wrong; UCI presents this version as the correction. No duplicated row (counted). Two fields were discretised before publication (employment duration, instalment rate: "discretized quantitative", UCI). The telephone field means a landline in one's own name, "remember that the data are from the 1970s" (UCI). |

## 3. Collection process

| Question | Answer |
|---|---|
| How was the data acquired? | From a bank's records of credits it granted (lab, quoting UCI: "actual credits"). Whether each answer was declared by the applicant, checked by a clerk or taken from the bank's accounts is **not documented**. **What it would change:** a self-declared "job" or "property" is weaker evidence than a verified one, and our letters quote those answers as reasons. |
| Who collected it, and how were they paid? | **Not documented.** |
| Over what period? | 1973 to 1975 (lab, quoting UCI). How long after the loan the outcome was observed is **not documented**. **What it would change:** "bad" after six months and "bad" after five years are different labels; we cannot say which one the model predicts. |
| Was there ethical review, notice or consent? | **Not documented**, and the data predates the GDPR by four decades. **What it would change:** for a real lender, training on customers' files needs a legal basis and a stated purpose (GDPR Articles 5 and 6); this public sample cannot show one. |

## 4. Preprocessing, cleaning, labelling

| Question | Answer |
|---|---|
| What was done before publication? | The amount went through an unknown monotonic transformation; several quantities were cut into bands; sex and marital status were merged into one code (UCI). The raw values are not published. |
| What does the lab do to it? | Nothing to the file: it ships "unchanged" (lab). In use: column names translated from the German abbreviations with the code table (`lab/data.py`, `COLUMNS`); codes shown as the form's options (`LABELS`); **amounts labelled in euros although they are Deutsche Mark, with no conversion**; each simulated application is one row "with the amount varied by up to 10%" (`vary`). The outcome column "never reaches the platform" (lab). |
| How was the label produced? | By the bank: the contract was complied with, or not (UCI). The rule (how many missed payments, over how long) is **not documented**. |
| Is the software that did it available? | The lab's is (`lab/data.py`, `lab/train.py`). The original transformation is not. |

## 5. Uses

| Question | Answer |
|---|---|
| What has it been used for? | A teaching and benchmarking dataset for credit scoring; UCI lists "Classification, Regression, Clustering" as tasks and notes that "a cost matrix can be used". At Norvane (the course's fictional lender): to train the two credit models (`lab/train.py`) and to simulate applicants (`lab/data.py`). |
| What should it not be used for? | **Estimating a real default or approval rate** (oversampled bad credits). **Any statement by sex** (not recoverable). **Deciding real applications today**: 1973-1975 incomes, prices and household situations, a Deutsche Mark amount relabelled in euros, and a "telephone" answer that no longer separates anyone. |
| What in its composition could harm people later? | The bad rate differs by group in the sample (41.3% under 25 against 22.4% at 35-49, model card), so a model learns age as a reason. Whether that gap existed in the bank's real portfolio, or was produced by the oversampling, **cannot be known from this data**: the model card must not present it as a fact about young borrowers. |

## 6. Distribution

| Question | Answer |
|---|---|
| How is it distributed? | Publicly, by the UCI Machine Learning Repository, DOI [10.24432/C5QG88](https://doi.org/10.24432/C5QG88); "donated on 6/19/2020" (UCI). |
| Under which licence? | Creative Commons Attribution 4.0 International (CC BY 4.0) (UCI). Reuse is allowed with attribution: *South German Credit [Dataset]. (2020). UCI Machine Learning Repository.* |
| Any other restriction? | None stated by UCI. |

## 7. Maintenance

| Question | Answer |
|---|---|
| Who maintains it? | UCI hosts it. A maintainer or contact for the data itself is **not documented** on the record. |
| Will it be updated? | **Not documented**; nothing suggests it: it is a historical sample. For Norvane this is the main point of the section: **the training data will never get newer**, so every retraining on it reproduces 1973-1975. A real lender would retrain on its own recent loans, and would need a data sheet for those. |
| Are older versions kept? | The uncorrected predecessor, *Statlog (German Credit Data)*, is still published by UCI, with the coding errors this version corrects. A result quoted from "German Credit" may come from either: check which. |
| Which copy does the lab use? | The files downloaded from UCI on 2026-11-05 (lab), kept unchanged in the labs repository. |

## What this sheet changes on the model card

The card ([`model-card.md`](model-card.md)) cannot be read without these
five facts:

1. **Bad risks were oversampled**: the card's bad rates and approval rates
   describe the sample, not a portfolio.
2. **The data is from 1973 to 1975**: the card measures the model on that
   population and no other.
3. **Only accepted credits are in it**: nothing on the card says how the
   model treats people the bank of 1973 would have refused.
4. **Sex cannot be recovered**: the card has rows by "personal status and
   sex", never by sex.
5. **Small groups**: 50 divorced or separated men, 37 foreign workers; a
   rate on 50 people moves by 2 points when one person changes.
