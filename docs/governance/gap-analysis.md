# Gap analysis: the credit model against the high-risk checklist

Norvane Finance's credit model is high-risk under the AI Act
([`classification.md`](classification.md)), and Norvane is both its provider
and its deployer. This table sets each obligation beside what the credit lab
does today.

**Evidence, not intentions.** "In the lab today" names the file or the
command that shows it, in the credit lab (`l03-governance` of the labs
repository, commit `4004141`, read and run on 2026-12-21) or in this
repository. Nothing is counted as covered because someone means to do it.

**Owners are roles**, the four of our operating model
([`team.md`](../operating-model/team.md)): credit product owner, credit
model owner, platform engineer, AI risk and governance lead. The high-risk
rules apply from 2 December 2027; the last four rows already apply.

| Article | Obligation | In the lab today | Missing | First step | Owner (a role) |
|---|---|---|---|---|---|
| 9 | A risk-management system, run over the model's whole life | **No system.** Pieces exist: four degradation levels (`lab/faults.py`), seven objectives with burn-rate alerts (`slo/slos.py`) | The risks are not listed anywhere: no register saying what can harm an applicant, how likely, and what limits it | Write the register's first five risks from what the lessons measured: refusals citing age, the form release read in the wrong unit, the unowned scorecard, the audit database down, the model unavailable | AI risk and governance lead |
| 10 | Data governance: data relevant and representative, examined for biases | **Partly, since this step.** `data/README.md` says where the data comes from; our [data sheet](datasheet.md) records what is not documented; `python -m lab.card` prints results by age, by the sex-and-status answer and by foreign-worker status | The bias found is decided on ([ADR 0003](../adr/0003-sensitive-attributes.md)) and **not yet corrected**: the lab's models still receive age and the sex-and-status answer; data from 1973-1975, accepted credits only, bad risks oversampled; no check of incoming applications against the training ranges | Carry out ADR 0003 (retrain without the two answers); then compare each week's applications with the training data, answer by answer | credit model owner |
| 11 | Technical documentation (Annex IV), kept up to date | **First pieces, since this step:** the [model card](model-card.md) and the data sheet; the training script is the only record of how the model was built (`lab/train.py`, fixed seeds) | Annex IV as a whole: the system's description, design choices, the thresholds 0.65 and 0.45 and why, validation results, changes over time. No card for the scorecard | Card the scorecard with `python -m lab.card --model scorecard`; write one page on why the thresholds are what they are | credit model owner |
| 12, 19, 26(6) | Automatic logs over the system's life, kept six months or more, within the bank's financial-law records | **Yes.** Every decision is recorded before it is released (`lab/decider.py`, `audit.append`), in a hash chain (`lab/audit.py`); `python -m lab.audit verify` walks it; the objective `decisions-recorded` (99.9%) pages when a write fails | The chain's head is copied nowhere, so an administrator who rewrites the chain is not caught (`lab.audit verify <anchor>` needs an anchor someone else holds); the retention period is a lab setting (`RETENTION_SECONDS`, 900 s), not a written policy | Copy `python -m lab.audit head` every hour to storage the platform's administrators cannot write, held by internal audit; write the retention period and the law it comes from | platform engineer; internal audit holds the anchors |
| 13 | Transparency to deployers: instructions for use | **No.** | No document says what the model is for, on whom it was measured, what it must not be used for, or how to read a referral. The model card's "intended use" is its first paragraph | Turn the model card's intended-use, caveats and by-group sections into instructions for the credit officers who review referrals | credit model owner |
| 14 | Human oversight, effective while the system is in use | **Partly.** Applicants scored between 0.45 and 0.65 are referred to a person (`lab/scorer.py`); level 2 sends every decline to a person, level 4 every application (`lab/decider.py`, `lab/faults.py`) | Nobody is named or trained to review; nothing records whether a reviewer ever disagrees with the score, so we cannot show the review is more than a signature (*SCHUFA*, C-634/21); approvals go out with no person at all | Name the reviewing role; record the reviewer's decision beside the model's in the audit trail and report the overturn rate at the quarterly review | credit product owner |
| 15 | Accuracy, robustness and cybersecurity, declared and held | **Partly.** Accuracy is measured (cross-validated AUC 0.787, model card); two objectives watch behaviour in use: `approval-rate-in-band` and `loans-repaid` (`slo/slos.py`); the form's schema refuses malformed applications (`lab/form.py`) | No accuracy level is declared or monitored by group; the schema cannot tell a duration in years from one in months: with the fault `form-v2` on, it refuses nothing and the approval rate is the only signal; cybersecurity has not been assessed | Add the approval rate by age band as an indicator, with a ticket when a band leaves its range; add a release test comparing each numeric answer's distribution with the training data | platform engineer, with the credit model owner |
| 17 | A quality management system, with an accountability framework | **No.** As a credit institution Norvane may meet most of it through its banking governance (Article 17(4)) | Nothing says who answers for the model, who approves a change to it, or how often it is reviewed | Our operating model: [`raci.md`](../operating-model/raci.md), [`change-workflow.md`](../operating-model/change-workflow.md), and the first quarterly review | AI risk and governance lead |
| 43, 49 | Conformity assessment and registration before the system is put into service | **No.** | Neither has been started; both need the rows above first | Plan them backwards from 2 December 2027: documentation complete two quarters before | AI risk and governance lead |
| 72 | Post-market monitoring: collect and analyse performance over the model's life | **Partly.** The dashboard *Credit platform: SLOs* (`grafana/dashboards/slo.json`) and the nightly re-scoring of granted loans (`lab/batch.py`) | No plan: nothing says what is collected, how often it is read, or what triggers a retraining. Defaults by group are not followed | Put the model card's by-group table on the 30-day review and the quarterly review sheet | credit model owner |
| 26 | Deployer: use as instructed, oversight by competent people, monitoring, logs | **Partly.** The logs are kept (row 12); the platform is monitored (row 15) | No instructions to follow (row 13); nobody assigned oversight "with the necessary competence, training and authority" (26(2)) | Assign oversight to a named role in [`team.md`](../operating-model/team.md), with the authority to move the platform to level 2 or 4 | credit product owner |
| 27 | Fundamental rights impact assessment before first use | **No.** | Not started. The model card already holds its hardest finding: under-25s are declined 32.7% of the time against 12.7% at 35-49 | Write the assessment from the model card: which applicants are affected, which harm (a refusal resting on age), how oversight works, what happens when the harm occurs | AI risk and governance lead |
| 4 | AI literacy of staff | **No.** | No training for the credit officers who review referrals or the agents who answer complaints about refusals | A one-hour session built on one refused applicant's record (`python -m lab.audit show <app_id>`): how to read the score, the reasons and the letter | AI risk and governance lead |
| GDPR 22, 13(2)(f); CCD 18(8)-(9); AI Act 86 | The refused applicant: reasons, human intervention, a way to contest | **Partly.** The letter states every reason in the form's own words and, on a decline, the three rights (`lab/letters.py`, `RIGHTS`); the reasons are found by swapping each answer for a typical good applicant's (`lab/scorer.py`, `assess`) | No channel behind the letter's promise: nothing receives a request for explanation or review, and no deadline is set for answering it; the method changes one answer at a time and misses reasons that only matter together | Open a review queue for contested decisions, with the complaint platform's 15-business-day clock; its volume goes on the quarterly review | credit product owner |
| CCD 6; AI Act 10(2)(f)-(g) | No discrimination on age or sex unless objectively justified; biases detected and mitigated | **Measured and decided, not yet done.** `python -m lab.card` (our run of 2026-12-21, appendix of the model card): 129 of 363 refusals and referrals quote age or the sex-and-status answer. [ADR 0003](../adr/0003-sensitive-attributes.md) decides to take both out of the model, with the cost measured on the lab | The models in the lab are unchanged; no written justification for the gap by age that remains (29.3% of under-25s refused against 13.0% at 35-49 without the two answers) | Release `gbm-2026.12.0` through the normal lane of the change workflow; write the justification, or decide further | credit product owner signs; credit model owner implements |
| GDPR 17 | Erasure, except what a legal obligation requires keeping | **Yes.** `python -m lab.audit erase <ref>` deletes the answers, reasons, letter and salt past the retention period, refuses inside it, and the chain still verifies | The retention period is not tied to a named legal obligation (row 12); no procedure for receiving the request | Write the retention schedule; route erasure requests through the same queue as contested decisions | AI risk and governance lead |

## What the table says, in three lines

1. **Two rows are covered** (the logs and erasure), both by the audit trail,
   and both share one hole: the proof is held by the people it should
   protect against. The anchor is the cheapest fix on this page.
2. **Eight rows are partly covered**, almost always in the same way: the
   mechanism exists in the lab and **no person is named** to use it.
   Our owners column is the starting point of the operating model.
3. **Six rows are empty.** Three of them are documents written from the
   model card (the instructions for use, the impact assessment, the first
   risks of the register): the card is not paperwork, it is what the rest is
   written from.

## What we would do first, and why

Carry out the decision on age and the sex-and-status answer
([ADR 0003](../adr/0003-sensitive-attributes.md)). It is the only gap an
applicant can already read in their own letter, the Consumer Credit
Directive has applied to it since 20 November 2026, and four other rows
(data governance, accuracy by group, the impact assessment and the letter)
cannot be closed before the new model is released.

Second, the anchor: one scheduled command and a place to keep its output,
for the only two rows that are otherwise covered.
