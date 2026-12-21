# AI Act classification: Norvane Finance's two AI systems

Both systems taken through the same four questions, in the same order, each
answer with its article and one fact about the system that decides it.
Articles are those of Regulation (EU) 2024/1689 (the AI Act) unless another
text is named; dates are the ones the course gives after the 2026 amendment
(Regulation (EU) 2026/1744).

This is a classification to argue from, not legal advice: Norvane's lawyers
decide what its obligations are.

## 1. The credit model

The system: `gbm-2026.11.0`, gradient-boosted trees, and its fallback
`scorecard-2026.11.0`, a logistic regression that takes every decision at
degradation level 3. They are one system with one purpose, so they get one
classification; the scorecard is named because it is easy to forget.

| # | Question | Answer | Article | The fact about the system |
|---|---|---|---|---|
| 1 | Is it an AI system? | **Yes** | 3(1): a system that "infers, from the input it receives, how to generate outputs such as predictions [...] or decisions" | Both models were fitted on 1,000 past credits (`lab/train.py`) and turn twenty answers into a probability of repaying. Nobody wrote the rule by hand. A logistic regression infers just as the trees do. |
| 2 | Is it a prohibited practice? | **No** | 5 | It scores one loan application for one lender. It is not social scoring across contexts and uses no manipulative technique. |
| 3 | Is its use listed in Annex III? | **Yes** | 6(2) and Annex III, point 5(b): "AI systems intended to be used to evaluate the creditworthiness of natural persons or establish their credit score" | The scorer returns approve, refer or decline from that probability (`lab/scorer.py`, thresholds 0.65 and 0.45): it is the creditworthiness assessment itself. |
| 4 | Can Article 6(3) take it out? | **No** | 6(3), last sentence: an Annex III system "shall always be considered to be high-risk where the AI system performs profiling of natural persons"; profiling is defined in GDPR Article 4(4) | It evaluates a person's economic situation from their personal data: that is profiling. The derogation is closed, whatever the technique and whoever reviews the referrals. |

**Tier: high-risk.**

**Norvane's role: provider and deployer.** It had the model developed and
puts it into service under its own name (Article 3(3)), and it uses it under
its own authority (Article 3(4)). It carries both lists.

### What follows, and from when

| Obligation | Article | Role | Applies from |
|---|---|---|---|
| Staff AI literacy | 4 | both | 2 February 2025 |
| Risk-management system over the model's life | 9 | provider | 2 December 2027 |
| Data governance; examination for biases | 10 | provider | 2 December 2027 |
| Technical documentation (Annex IV) | 11 | provider | 2 December 2027 |
| Automatic recording of events (logs) | 12 | provider | 2 December 2027 |
| Transparency to deployers, instructions for use | 13 | provider | 2 December 2027 |
| Human oversight built in | 14 | provider | 2 December 2027 |
| Accuracy, robustness, cybersecurity | 15 | provider | 2 December 2027 |
| Quality management system | 17 | provider | 2 December 2027 |
| Logs kept at least six months, within the bank's financial-law records | 19, 26(6) | both | 2 December 2027 |
| Conformity assessment and registration before putting into service | 43, 49 | provider | 2 December 2027 |
| Use as instructed; oversight by trained people with authority; monitoring | 26 | deployer | 2 December 2027 |
| Fundamental rights impact assessment before first use | 27(1), which names Annex III 5(b) | deployer | 2 December 2027 |
| Post-market monitoring | 72 | provider | 2 December 2027 |
| A clear explanation of the system's role in a decision | 86 | deployer | with the high-risk rules; the GDPR and the CCD already give it for credit |
| Special categories may be processed strictly for bias detection | 4a | provider | 27 July 2026 (a permission, not a duty) |

**Outside the AI Act, and already applying:**

| Obligation | Text | From |
|---|---|---|
| No solely automated refusal without human intervention, a voice and a way to contest | GDPR 22 | in force |
| Tell the person a decision is automated, with meaningful information about the logic | GDPR 13(2)(f), 15(1)(h) | in force |
| No discrimination on the Charter's grounds, age and sex included, unless objectively justified | CCD (Directive (EU) 2023/2225) 6 | 20 November 2026 |
| No special categories in the assessment; explanation, point of view, review; tell a rejected consumer | CCD 18(3), 18(8), 18(9) | 20 November 2026 |

The gap between these lists and what the lab does today is in
[`gap-analysis.md`](gap-analysis.md).

### What would change this class

- **A different purpose.** Annex III 5(b) excepts "AI systems used for the
  purpose of detecting financial fraud". The same trees, used only to flag
  fraudulent applications, would not be high-risk under this point. The
  technique does not move the class; the purpose does.
- **Nothing about who reviews.** A credit officer reading referrals does not
  take the system out: Article 6(3) is closed by profiling, and *SCHUFA*
  (C-634/21) says a score a lender "draws strongly" on is an automated
  decision.
- **Buying the model.** Norvane would then be deployer only: the vendor
  carries Articles 9 to 17; Norvane keeps Articles 26 and 27 and needs the
  vendor's documentation to meet them.

## 2. The complaint system

The system: the triage service, where an LLM reads each complaint and
returns a product, an issue and two flags, and the drafter, where the same
LLM writes a first reply for an agent to edit (`lab/triage.py`,
`lab/drafter.py`).

| # | Question | Answer | Article | The fact about the system |
|---|---|---|---|---|
| 1 | Is it an AI system? | **Yes** | 3(1) | An LLM infers a product and an issue from free text, and generates a draft. |
| 2 | Is it a prohibited practice? | **No** | 5 | It sorts letters and drafts replies; it manipulates nobody and scores nobody. |
| 3 | Is its use listed in Annex III? | **No** | 6(2), Annex III | Routing a complaint to a team and drafting a reply appear in none of the annex's areas. It decides who answers, not what the customer gets: a person investigates and sends the reply. |
| 4 | Article 6(3)? | Not reached | 6(3) | The derogation only matters for a system listed in Annex III. |

**Tier: not high-risk.** No Chapter III duty applies. What does:

| Obligation | Text | From |
|---|---|---|
| Staff AI literacy: the agents who edit drafts, the desk that re-routes | AI Act 4 | 2 February 2025 |
| A lawful basis, a purpose, a retention period and controlled access for the letters, including where they are copied into LLM spans | GDPR 5, 6 | in force (our [ADR 0002](../adr/0002-telemetry.md) decides what the spans keep) |
| A reply within 15 business days for payment products | PSD2 101(2) | in force (our `answered-in-time` objective) |

**Norvane's role: provider of the triage and drafting system**, which it
built and runs under its own name, **and deployer of the LLM** inside it,
which comes from a provider (in real mode, `claude-haiku-5-5`).

### What Article 50 would require if the drafter answered customers directly

Today an agent reads and edits every draft before a customer sees anything
(`lab/world.py`, `pickup` then `answer`). Nobody interacts with the LLM.
If Norvane let the drafter send its reply itself:

- **Article 50(1)** would apply: a system "intended to interact directly
  with natural persons" must be designed so that those people "are informed
  that they are interacting with an AI system". Every reply would have to
  say so, from 2 August 2026.
- **Article 50(2)** asks providers of systems generating text to mark their
  output as artificially generated. Whether, and how, it would apply to
  drafted replies is a question for Norvane's lawyers; we do not settle it.
- It would also stop being a drafting aid: a wrong reply would reach the
  customer with no person in between, so the change belongs in the normal
  lane of our change workflow, with risk and governance consulted
  ([`change-workflow.md`](../operating-model/change-workflow.md)).

### Two things we flag rather than classify

- **The `vulnerable` flag.** Triage marks a customer as vulnerable from
  what their letter says (age, military service, illness). That is an
  evaluation of a person from personal data, and a letter that mentions an
  illness holds health data, a special category under GDPR Article 9(1).
  The flag only sends the complaint to more careful handling; if it were
  ever used to decide what a customer is offered, the classification would
  have to be done again.
- **A new use is a new classification.** If triage's output were reused to
  score customers (who complains often, who is "difficult"), that would be
  a different intended purpose. Our inventory
  ([`inventory.md`](../operating-model/inventory.md)) lists who reads each
  model's output so that such a reuse is seen.

## The two side by side

| | Credit model | Complaint system |
|---|---|---|
| AI system (3(1)) | yes | yes |
| Prohibited (5) | no | no |
| Annex III | **yes, 5(b)** | no |
| Profiling closes 6(3) | **yes** | not reached |
| **Tier** | **high-risk** | not high-risk; Article 50 if the drafter answered customers |
| Norvane's role | provider and deployer | provider of the system, deployer of the LLM |
| High-risk rules from | 2 December 2027 | none |
| Already applying | GDPR 22, CCD 6 and 18, AI Act 4 | GDPR, PSD2 101, AI Act 4 |

The complaint system uses the more complex technique and has the lighter
class. **The class follows what a system is for.**
