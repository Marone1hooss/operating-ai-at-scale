# 0002: LLM spans record no content; every trace is kept

- **Status:** accepted
- **Date:** 2026-12-22
- **Author:** Marouane Housni
- **Lesson:** L02

Two decisions about what the platform's telemetry keeps: what an LLM call's
span records, and which traces are stored. Both rest on figures measured on
our own lab during the night of 2026-12-21 to 22; the runs are listed at
the end.

## Context

Since the lesson 2 upgrade every complaint leaves a trace of 10 or 11 spans,
and two of them are LLM calls (`messages.create`, one for triage, one for
the draft). With the lab's defaults those two spans record the whole
request and the whole answer:

| One complaint's trace, attributes only | Content recorded (default) | Content masked |
|---|---|---|
| Trace | `0602cdad38a72b2bbac964a416d3e8bd` | `27a88fa0de3ecdb1992b1339bc9b1d38` |
| Triage's LLM span | 22 attributes, 4,787 bytes | 13 attributes, 369 bytes |
| The drafter's LLM span | 22 attributes, 3,746 bytes | 13 attributes, 369 bytes |
| The eight other spans | 1,435 bytes | 1,442 bytes |
| **Whole trace** | **9,968 bytes** | **2,180 bytes** |

In the first trace the customer's letter is stored **four times**: in
`llm.input_messages.1.message.content` and again inside `input.value`, for
triage and for the drafter. The two LLM spans are 86% of the trace.

Three facts about Norvane weigh on both decisions:

- **A complaint is personal data, and often more.** A customer explaining
  why a payment was missed writes about illness, a job lost, a death in the
  family. The lab's letters are public and pseudonymised; a bank's are not.
- **The trace store is read by every engineer on call**, day and night
  ([on-call charter](../on-call-charter.md)). None of them needs to read a
  customer's letter to do that job, with one exception discussed below.
- **The platform receives 2 complaints a second**: about 20 spans a second
  (19.7 measured), 1.7 million a day.

## Decision 1: what the LLM spans record

### Options considered

| Option | What the span keeps | For | Against |
|---|---|---|---|
| **A. Everything** (the lab's default) | model, tokens, latency, finish reason, **the prompt, the letter, the answer** | "why did the model call this a mortgage?" is answered by reading the span | the trace store becomes a store of customers' letters, readable by the whole rota; 2.13 GB a day into Tempo |
| **B. No content** | model, tokens, latency, finish reason; `input.value` and `output.value` read `__REDACTED__` | the letter stays where it already is, in the complaint's record, under that system's access rules; 0.60 GB a day | the span no longer explains an answer by itself; Phoenix loses its prompt-and-answer view |
| **C. Answers only** | as B, plus the model's answer | triage's answer is a classification, not a letter | the drafter's answer **is** a letter to the customer; the lab's switch is per platform, not per service, so this needs code we would have to write and test |
| **D. Content in Phoenix only**, restricted and short-lived | Tempo as B; Phoenix as A, for the model owner, 7 days | keeps the debugging view for the one role that needs it | a second personal-data store to secure, a collector pipeline to write, and access control Phoenix does not have in the lab (`PHOENIX_ENABLE_AUTH: "false"`) |

### Criteria

1. **Who can read a customer's letter, and is it who should?** The duty is
   the GDPR's: data minimisation and storage limitation (Article 5(1)(c)
   and (e)), protection by design and by default (Article 25).
2. **Can the engineer on call still answer an incident's questions?**
3. **Bytes**, measured.
4. **Can we put it in place and check it today?**

| | 1. Who reads the letter | 2. On-call's questions | 3. Tempo's intake | 4. In place today |
|---|---|---|---|---|
| A | every engineer on call | all, from the span | 2.13 GB a day | yes (default) |
| **B** | **only who can open the complaint** | all but one (below) | **0.60 GB a day** | **yes: two variables, checked** |
| C | every engineer reads every draft | most | not measured | no |
| D | the model owner, if Phoenix is secured | all, for one role | 0.60 GB, plus Phoenix | no |

### Decision

**B: the LLM spans record no content, for triage and for the drafter.**
`compose.yaml` sets `OPENINFERENCE_HIDE_INPUTS` and
`OPENINFERENCE_HIDE_OUTPUTS` to `true` by default.

- **Who may read content:** nobody through the telemetry. The letter and
  the model's answer are read in the complaint's own record, by the people
  who may open that complaint. Our spans and every log line carry
  `complaint.id`, which is the reference from a trace to the letter.
- **For how long:** traces and logs 30 days at Norvane, the length of the
  objectives' window, so that a post-mortem written within five business
  days and a quarterly review of the budget can still open them. The lab's
  Tempo keeps 24 hours (`tempo/tempo.yaml`), which we leave: a laptop's
  disk is not a bank's.
- **The exception:** the complaints model owner evaluating a prompt needs
  letters and answers together. That is done on a labelled sample in the
  model owner's own environment, not by reading production traces. A
  developer who wants to see content on their own laptop, with the public
  complaints only, sets both variables to `false` in `.env`.

### Consequences

**Easier.** The trace store no longer holds letters. It still holds
complaint ids, which are personal data as long as someone can link them to
a customer, so it stays inside the bank's perimeter; but it holds the
minimum an operator needs. Tempo's intake falls by 72%, from 2.13 to 0.60
GB a day, with exactly the same spans (19.4 a second against 19.7).

**Harder.** The one question the on-call engineer can no longer answer from
a span is *why did the model give this answer to this letter?* It now takes
a second step, by a person allowed to open the complaint. In our incident
of 2026-12-22
([post-mortem](../postmortems/2026-12-22-provider-overload.md)) nothing
needed the content: every line of its evidence is an outcome, an exception
type, a duration or a queue length. (That lab ran before this record was
merged, so its spans still held the letters; the post-mortem used none.) A prompt incident
like `triage-v2` would be different: there the engineer sees *that*
complaints reach no team and rolls back; *which names* the new prompt uses
is the model owner's to read, in the prompt, not in a trace.

**To watch.** An incident in which the on-call engineer needed content and
could not get it in time reopens this record, with option D as the
candidate.

## Decision 2: which traces are stored

### Options considered, and measured

Four runs of 15 minutes on a dedicated copy of the lab, recreated from
nothing each time, with the same two faults at the same minutes (`llm-slow`
from minute 4 to 7, `llm-overloaded` from minute 10 to 13). The truth is
the services' own log lines, which are never sampled: for the trace id of
every log line, Tempo was asked whether it had the trace.

| | **No sampling** | **Head, 1 in 10** | **Tail** (`collector/tail-sampling.yaml`) | **No sampling, content masked** |
|---|---|---|---|---|
| Run (UTC) | 21 Dec 23:49 to 00:04 | 22 Dec 00:13 to 00:28 | 22 Dec 00:36 to 00:51 | 22 Dec 01:02 to 01:17 |
| Complaints received | 1,688 | 1,687 | 1,692 | 1,670 |
| Complaints whose trace is kept | 1,679 of 1,679 | 166 of 1,683 (9.9%) | 233 of 1,680 (13.9%) | 1,661 of 1,661 |
| Spans the services send, per second | 19.7 | **1.9** | 19.7 | 19.4 |
| Spans Tempo receives, per second | 19.7 | 1.9 | 2.6 | 19.5 |
| **Tempo's intake, per day** | **2.13 GB** | **0.22 GB** | **0.35 GB** | **0.60 GB** |
| Collector memory, at most | 246 MiB | 211 MiB | 250 MiB | 243 MiB |
| **Triage failures kept** | 5 of 5 | **1 of 6** | 11 of 11 | 14 of 14 |
| **Template drafts kept** (the drafter's LLM call failed) | 21 of 21 | **1 of 31** | 32 of 32 | 26 of 26 |
| Complaints routed after 30 s, kept | none occurred | none occurred | 12 of 12 | 15 of 15 |
| Receipt to routing, median, from the kept traces | 0.72 s | 0.77 s | 0.78 s | 0.72 s |
| ... the same, for every complaint | 0.72 s | 0.73 s | 0.70 s | 0.72 s |

Each column is its own run, and the lab is random: the counts of failures
(5, 6, 11, 14) are what three minutes of a 30% refusal rate happened to
produce. Read each column on its own share.

### Criteria

1. **When a metric moves, do we have the traces that explain it?** The
   failed, the slow and the fallen-back complaints are the ones an incident
   is about.
2. **What does it cost to store?**
3. **How soon can a trace be read?** In an incident the engineer looks at
   the last minutes.
4. **Do our dashboard's links still work?** Six panels of
   [`dashboard.md`](../dashboard.md) open traces or logs.

| | 1. The traces of an incident | 2. Storage | 3. Delay | 4. Our links |
|---|---|---|---|---|
| **No sampling** | all of them | 2.13 GB a day; **0.60 with decision 1** | none | all work |
| Head, 1 in 10 | **1 failure in 6, 1 fallback in 31** | 0.22 GB a day, and the saving starts in the services | none | a link opens one complaint in ten, by chance |
| Tail | all of them | 0.35 GB a day | **150 s**: the collector holds every trace that long before deciding (`decision_wait`) | work, 150 s late |

### Decision

**No sampling: every trace is kept**, with content masked (decision 1).
At 2 complaints a second and 0.60 GB a day, 30 days of traces are about 18
GB before compression. That is cheap next to what it buys: in our
incident every stranded complaint had its trace (69 trace ids read from
the log lines, 69 found in Tempo), and none of the last two and a half
minutes was hidden behind a sampler's wait.

**Head sampling is rejected at any volume we can foresee**: it would have
kept one triage failure in six.

**Tail sampling is the policy we would move to**, and the lab's file is
ready for it, when the volume is ten times today's (20 complaints a
second, about 6 GB a day masked). It kept every failed, fallen-back and
slow complaint in 14% of the traces.

### Consequences

**Easier.** Nothing to explain when a trace is missing, because none is.
Counts made from traces equal counts made from metrics.

**Harder.** The store grows with traffic, one for one. Masking paid for
most of it: masked and unsampled (0.60 GB a day) costs less than twice
what tail sampling costs with content (0.35).

**To watch.** Tempo's intake per day is a panel of row 5 of the dashboard.
Above 5 GB a day, this record is reopened with the tail policy, and with
its three traps in mind: the 150-second wait; averages computed from a
tail-sampled store, which are biased by design (0.78 s against 0.70 s in
our run, on a quiet lab); and traces that outlive the wait. In the
incident a stranded complaint's trace lasted 26 minutes 47 seconds
(`efc738110d12a30fb74ec8147f5f6c72`): its failed LLM call at the start,
its requeue 19 minutes later, its late answer at the end. A tail sampler
decides after 150 seconds, on the spans it has by then. We have not tested
what it does with the spans that arrive afterwards, and that test comes
before any move to tail sampling.

## Where the figures come from

- Lab at commit `3696578` (lesson 2's lab on our objectives), one copy
  recreated with `docker compose down -v` and `up -d` before each run; the
  fourth run with this branch's `compose.yaml`.
- Sampling set in `.env` as `LAB.md` describes; the faults switched by a
  script at fixed minutes.
- Intake and spans: `tempo_distributor_bytes_received_total`,
  `tempo_distributor_spans_received_total`,
  `otelcol_receiver_accepted_spans`, `rate(...[15m])` at the end of each
  run. Collector memory: `max_over_time(otelcol_process_memory_rss[15m])`.
- Truth: Loki, `{service_name="triage"} |= "complaint routed"`,
  `|= "triage failed"`, and `{service_name="drafter"} |= "draft written"`
  with `source="template"`, over the run; then one request to Tempo per
  trace id, five minutes after the end of the run so that the tail
  sampler's wait had passed.
- Phoenix was not used as a measure: its container measured 140 MB after
  the unsampled run and 118 MB after the run that sent it a tenth of the
  spans, so most of that size is not our spans, and we could not separate
  the two.
