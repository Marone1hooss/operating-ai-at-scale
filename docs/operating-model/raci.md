# RACI for the five processes

Who does the work (**R**, responsible), who answers for the outcome and
signs it off (**A**, accountable), who is asked before (**C**, consulted) and
who is told after (**I**, informed), for the five things that happen to a
model once it is built.

Two rules, checked row by row below:

1. **One A per row.** Two accountable people means each can assume the other
   decided.
2. **The A of a change is never its R.** Regulation (EU) 2024/1774,
   Article 17(1)(b), asks for "mechanisms to ensure the independence of the
   functions that approve changes and the functions responsible for
   requesting and implementing those changes".

The roles are those of [`team.md`](team.md). "Product owner" and "model
owner" mean the ones of the system concerned: for the complaint platform,
the complaints product owner and the complaints model owner; for the credit
platform, the credit ones.

## The chart

| Activity | Product owner | Model owner | Platform engineer | Risk and governance | Management body | Internal audit |
|---|---|---|---|---|---|---|
| **Release** (a model, a prompt, a form, a threshold, a letter) | **A** | R | C: which objectives can move, and is the rollback one switch | C: can it change a decision about a person | | |
| **Incident** | I | C: is the model's output still right | **A**, R (the engineer on call) | I; C when a legal deadline or a decision about a person is affected | I if major | |
| **Retraining** | C: has the purpose or the population changed | R | C: capacity, and the release that follows | **A** | | |
| **Data-source change** (a new field, a new supplier, a new form) | **A** | R | C: does the schema still refuse what it should | C: is the new data lawful to use, and is it a proxy for a protected attribute | | |
| **Retirement** | **A** | R: what replaces it, and who was reading its output | R: switches it off, removes the code path | C: which records must be kept, and for how long | I | I |

Every consulted cell says what the person is asked: "C" alone would be a
meeting invitation.

## Each row against the separation rule

| Row | A | R | Does it hold? |
|---|---|---|---|
| Release | product owner | model owner | **Yes.** The author of a prompt, a form or a model does not approve it. This is the row incident I1 broke: the author of triage prompt v2 wrote, tested, approved and shipped it alone |
| Incident | platform engineer | platform engineer | **A and R are the same person, on purpose: an incident is not a change.** Whoever can act must be able to decide without a meeting. An emergency change made during it (a rollback, a move to another degradation level) is recorded at once and approved afterwards by the product owner, within one business day, as Article 17(1)(f)-(g) of the same regulation allows: see the emergency lane of [`change-workflow.md`](change-workflow.md) |
| Retraining | risk and governance | model owner | **Yes.** The second line signs because a retrained credit model refuses different people; the model owner, who did the training, cannot sign it |
| Data-source change | product owner | model owner | **Yes.** Same reason as a release. This is the row the credit lab's form v2 broke: the web team changed a field and nobody on this chart was asked |
| Retirement | product owner | model owner and platform engineer | **Yes.** Two people do the work and neither decides it; the product owner decides because retiring a model changes what the business gets when something fails |

## The two cells we argued most

**Who is accountable for an incident: the platform engineer or the product
owner?**

- *The alternative:* the product owner, because the harm is theirs: missed
  deadlines belong to the complaints business, wrong refusals to the credit
  business.
- *What we chose:* the platform engineer on call. At 3 a.m. the person who
  can roll a prompt back in one command must not need a signature first:
  the rollback of incident I1 is a single switch
  ([`runbooks/triage-v2.md`](../runbooks/triage-v2.md)), and every minute
  spent reaching someone to approve it is a minute of complaints sent to no
  team.
- *What the product owner keeps:* the decisions that are not urgent and are
  theirs. Moving the complaint platform to level 4 (no automatic triage)
  for more than one hour, and anything said to customers or to the
  regulator, is the product owner's call, written in each runbook.
- *What we took back after the incident of 2026-12-22:* the complaint
  platform's level 3 (keyword rules). The engineer on call could switch to
  it alone and did, as the runbook said; it cost about eighteen times what
  the failure itself had cost
  ([post-mortem](../postmortems/2026-12-22-provider-overload.md)). It is
  now the product owner's decision. The rollback stays the engineer's.

**Who is accountable for a retraining: the risk and governance lead or the
product owner?**

- *The alternative:* the product owner, as for a release. A retrained model
  is a release, and one A for both rows would be simpler.
- *What we chose:* the risk and governance lead, **for the credit model**.
  Our model card shows why: the same data and the same code give a model
  that declines under-25s 32.7% of the time and applicants aged 35 to 49
  12.7%. A retraining can move those figures with nobody having changed a
  line of code, and no test in the release lane looks at them unless
  someone independent asks. A second-line signature here is the EBA's
  "involved in approving [...] significant changes" (EBA/GL/2021/05,
  paragraph 168) made concrete.
- *The cost:* a retraining waits for one more person. We accept it for
  credit, where retraining is rare. **For the complaint platform there is
  no retraining row to sign:** its model is a provider's, and a new model
  version from the provider is a *release* (A: complaints product owner).

## What the chart does not do

A RACI shows the gaps and the overlaps; it makes nobody do anything. It is
enforced in one place: a pull request or a change record that cannot be
merged without the approval of the row's A
([`change-workflow.md`](change-workflow.md)).
