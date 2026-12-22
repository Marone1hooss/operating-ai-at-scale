# The observability dashboard

**Where:** [`grafana/dashboards/observability.json`](../grafana/dashboards/observability.json),
loaded by Grafana at start, in the folder *Lab*, as *Complaint platform:
observability* (`http://localhost:3000/d/platform-observability`).

**Kept as code:** the JSON is built by
[`grafana/observability.py`](../grafana/observability.py), which reads the
objectives from `slo/slos.py`. Change an objective and rebuild: row 1
follows. Nobody edits the JSON, and nobody edits the dashboard in Grafana:
the next build would overwrite it.

    python grafana/observability.py
    docker compose restart grafana

**What it is for.** Lesson 1's dashboard (*Complaint platform: SLOs*)
answers one question: are we inside our objectives? This one is where an
incident starts. Its five rows are in the order the questions come when a
page arrives, and each row either answers its question or sends the reader
to the next: **are we failing anyone, which service, is it the model,
where is the work waiting, and can we trust what we are looking at.** A
link at the top goes back to lesson 1's dashboard for the nine objectives
in full.

**Three clicks to a complaint.** Six panels carry a link (the arrow beside
their title) that opens Grafana's Explore on the traces or the log lines
behind the graph, over the dashboard's own time range, with the query
already written. A graph says *how many*; the link says *which ones*:

| Panel | Opens |
|---|---|
| Triage: receipt to routing | Tempo: `{ span.triage.seconds_since_receipt > 30.0 }`, the complaints routed late, each with its trace |
| LLM call time | Tempo: `{ name = "messages.create" && duration > 2s }`, the slow calls |
| Complaints triage gave up on | Loki: `{service_name="triage"} \|= "triage failed"`, one line per stranded complaint, with its id, its trace and the exception |
| Drafts by source | Loki: `{service_name="drafter"} \|= "draft written" \| source="template"` |
| Sent back by a team, and unassigned | Loki: `{service_name="world"} \|= "complaint sent back"` |
| Deadlines missed | Loki: `{service_name="world"} \|= "complaint answered" \| within_deadline="no"`, the late answers; each line's trace shows where the days went |

**Our own panels.** Three panels are not in the lecture's list. Each
answers a question an incident asked and the dashboard could not answer:

| Panel | The question | Where it came from |
|---|---|---|
| *Complaints triage gave up on, per minute* (row 3) | how many complaints are in no queue, and since when? | Reading `lab/triage.py` on 2026-12-21 showed that a complaint whose LLM call fails is marked `triage_failed` and left there. In the [post-mortem of 2026-12-22](postmortems/2026-12-22-provider-overload.md) the burn rate said "33 times too fast" for 17 minutes and nothing said "62 complaints nobody will ever read". The minute this panel leaves zero is the age of the oldest of them, which is what the runbook decides on |
| *Desk backlog, in minutes of desk work* (row 4) | how long will a complaint sent to the desk now wait there? | Built before the incident, with thresholds at 15 and 60 minutes that we had no reason for. In the incident it read 16 two and a half minutes after the switch to level 3 and six minutes before the desk's page, in orange, and nobody was asked to look. **Changed after the post-mortem** (its action 5): orange at 3, red at 10. One minute at the desk is one of a complaint's 15 days |
| *Deadlines missed, per minute* (row 4) | when did the late answers begin and end, and which complaints are they? | **Added after the post-mortem.** We wrote its impact section from this query, typed by hand. Row 1 gives `answered-in-time` as a share over an hour, which was still 96% when 30 deadlines a minute were being missed |


## Row 1. The objectives: are we failing anyone, and how fast?

**The question: are customers being failed, and how fast is the budget going?**
Our four headline objectives first, each as the share of good events over
the last hour, red under its objective. Then the burn rate of all nine on
one graph: the same number the alerts use, so the graph and the page
cannot disagree. If everything here is green and flat, the incident is
not ours.

| Panel | Query (PromQL) | Why it is there |
|---|---|---|
| triaged-in-time | `1 - slo:error_ratio{slo="triaged-in-time",window="1h"}` | Complaints routed to a queue within 60 s of arriving. Objective 99.9%; the figure is the last hour. Red under the objective. |
| valid-triage | `1 - slo:error_ratio{slo="valid-triage",window="1h"}` | LLM triage attempts that return a complete, valid answer. Objective 99.0%; the figure is the last hour. Red under the objective. |
| reached-a-team | `1 - slo:error_ratio{slo="reached-a-team",window="1h"}` | Triaged complaints whose product leads to a team (not left unassigned). Objective 99.9%; the figure is the last hour. Red under the objective. |
| answered-in-time | `1 - slo:error_ratio{slo="answered-in-time",window="1h"}` | Payment-product complaints answered within 15 business days (PSD2), counted at each deadline. Objective 98.0%; the figure is the last hour. Red under the objective. |
| Burn rate of every objective, last 5 minutes | `slo:error_ratio{window="5m"} / on (slo) group_left () (1 - slo:objective)` | How fast each of the nine objectives spends its budget: 1 is the pace that uses exactly the budget in 30 days, 14.4 is the fast page's threshold. The one that leaves the floor first names the incident. |

## Row 2. The golden signals, per service: which service?

**The question: which service?** Latency, traffic and errors for the two
services that answer requests (the gateway and the drafter), and for
triage, which answers none, the time from receipt to routing: for a queue
worker that is the latency its customers feel. Saturation is row 4: on
this platform it is queues, not processors.

| Panel | Query (PromQL) | Why it is there |
|---|---|---|
| Latency, 95th percentile | `histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[1m])))` | Which service slowed down. The drafter's line is what an agent waits for. |
| Triage: receipt to routing, 95th percentile | `histogram_quantile(0.95, sum by (le) (rate(complaint_triage_seconds_bucket[1m])))` | The time a complaint waits before a team has it: the queue and the LLM call together. The link opens the traces of the complaints routed after 30 s, each with its queue wait. **Linked:** *Traces: complaints routed after 30 s*. |
| Traffic, requests per second | `sum by (service) (rate(http_requests_total{route!="unmatched"}[1m]))` | Is work arriving at all, and at which service does it stop. |
| Errors, share of requests | `sum by (service) (rate(http_requests_total{code=~"5.."}[1m]) or rate(http_requests_total{route!="unmatched"}[1m]) * 0) / sum by (service) (rate(http_requests_total{route!="unmatched"}[1m]))` | Server errors (5xx) per service: a service that answers, but wrongly. |

## Row 3. The LLM: is it the model?

**The question: is it the model, or the provider behind it?** What the
LLM calls return, how long they take with the SDK's retries inside, what
the answers look like (cut off, invalid), what they cost, and the
degradation level, which changes how every other panel in the row should
be read. Two panels here say what happened to the *work* when the LLM
failed: complaints given up on, and drafts that fell back to the
template.

| Panel | Query (PromQL) | Why it is there |
|---|---|---|
| LLM calls by outcome, per second | `sum by (service, outcome) (rate(llm_requests_total[1m]))` | ok, http_529 (overloaded), connection_error (timeout or unreachable): is the provider refusing, slow, or gone. |
| LLM call time, retries included, 95th percentile | `histogram_quantile(0.95, sum by (service, le) (rate(llm_request_duration_seconds_bucket[1m])))` | One call from our code can be three requests to the provider: this is what our code waited. The link opens the slow calls' traces. **Linked:** *Traces: LLM calls over 2 s*. |
| Complaints triage gave up on, per minute | `(sum(rate(triage_outcomes_total{outcome="failed"}[1m])) or vector(0)) * 60` | OUR PANEL. A complaint whose LLM call failed after the SDK's retries is marked triage_failed and is in no queue: nobody will read it until `python -m lab.retriage requeue` is run (runbooks/llm-unreachable.md). Any value above 0 is work to repair. The link lists them, one log line each, with its complaint id and trace. **Linked:** *Logs: triage failed*. |
| Drafts by source, per minute | `sum by (source) (rate(drafts_total[5m])) * 60` | llm or template: the template means the drafter's LLM call failed or timed out, or the platform is at level 2 or more. The link lists the template drafts. **Linked:** *Logs: drafts from the template*. |
| Why replies stopped | `sum by (service, reason) (rate(llm_stop_reasons_total[1m]))` | end_turn is a complete answer; max_tokens is one cut off, which then fails validation. |
| Triage answers failing validation, share | `(sum(rate(triage_attempts_total{result="invalid"}[5m])) or vector(0)) / sum(rate(triage_attempts_total[5m]))` | The input-validity objective's raw signal (valid-triage, 99%). |
| LLM cost, USD per hour (simulated) | `sum(rate(llm_cost_usd_total[15m])) * 3600` | Halves at level 2 (no draft calls), zero at level 3. |
| Degradation level | `max(degradation_level)` | 1 full service, 2 template drafts, 3 keyword rules, 4 everything to the desk (docs/degradation.md). |

## Row 4. The queues: where is work waiting?

**The question: where is work waiting, and can it afford to?** The two
queues, what feeds the desk's, how long the desk needs to empty it, and
the deadlines missed in the end. This is the row the incident of
2026-12-22 was decided on, and the one we changed after it.

| Panel | Query (PromQL) | Why it is there |
|---|---|---|
| Triage queue and dispatch desk queue | `max(triage_queue_depth)`<br>`max(dispatch_queue_depth)` | Complaints waiting for the LLM, and complaints waiting for a person. The desk's line is red above 50, the limit of the desk-queue-short objective. |
| Sent back by a team, and unassigned, per minute | `sum(rate(routing_sent_back_total[5m])) * 60`<br>`(sum(rate(triage_outcomes_total{outcome=~"unassigned\|dispatch"}[5m])) or vector(0)) * 60`<br>`sum(rate(dispatch_rerouted_total[5m])) * 60` | What feeds the desk: complaints a team says are not theirs (routed-right) and complaints with no team (reached-a-team). The desk re-routes 12 a minute. **Linked:** *Logs: complaints sent back*. |
| Desk backlog, in minutes of desk work | `max(dispatch_queue_depth) / clamp_min(sum(rate(dispatch_rerouted_total[5m])) * 60, 1)` | OUR PANEL. The desk's queue divided by what the desk re-routed per minute over the last five: how long a complaint sent to the desk now will wait there. One minute is one business day of the 15 a complaint has. Orange at 3, red at 10, since the post-mortem of 2026-12-22: it read 16 two and a half minutes after the switch to level 3, six minutes before the desk's page, and was still orange (docs/postmortems/). |
| Deadlines missed, per minute | `sum(rate(complaint_deadlines_total{result="breached",psd2="yes"}[1m])) * 60`<br>`sum(rate(complaint_deadlines_total{result="breached",psd2="no"}[1m])) * 60` | OUR PANEL, added after the post-mortem of 2026-12-22. Complaints whose 15 days ended without an answer, payment products apart (the legal deadline). Row 1 gives the share over an hour; this gives the minute the misses begin and end, 15 days after their cause: the bill, not the alarm. The link lists the late answers, each with its trace: the trace shows where the days went. **Linked:** *Logs: complaints answered after their deadline*. |

## Row 5. The telemetry itself: what does it cost, and is it working?

**The question: can we trust the four rows above?** A dashboard that is
blank because the telemetry stopped looks like a quiet night. The
collector's spans in and out, what the trace store receives a day (the
figure [ADR 0002](adr/0002-telemetry.md) decides on), and the number of
series in Prometheus, which is where a label with one value per complaint
shows first.

| Panel | Query (PromQL) | Why it is there |
|---|---|---|
| Spans into and out of the collector, per second | `sum(rate(otelcol_receiver_accepted_spans[1m]))`<br>`sum by (exporter) (rate(otelcol_exporter_sent_spans[1m]))` | In and out should match, per exporter (Phoenix gets the LLM spans only). Out falling under in means traces are being lost; both at zero means the services stopped sending. |
| Tempo's intake, GB per day at this pace | `sum(rate(tempo_distributor_bytes_received_total[15m])) * 86400` | What the trace store receives, from its own counter. The figure ADR 0002 decides on. |
| Series Prometheus holds | `prometheus_tsdb_head_series` | A label with one value per complaint shows here as a line that climbs and never comes down (the lecture's incident 4). |

## What this dashboard cannot show

**It cannot show whether triage's answer was right**: a complaint sent to
the wrong team appears only when that team sends it back, half a day to
two days later, a wrong priority or a poor draft never appears at all, and
the time a complaint spends at the dispatch desk is a gap between two
spans, because the desk's work leaves no span and no log line.

## Checked

Every panel's query returned data on our lab on 2026-12-22 at 01:50 UTC,
during the incident the post-mortem describes, and the six links' queries
each returned traces or log lines for that hour (01:00 to 02:10 UTC). Panel by panel, the
queries above are copied from the JSON by a script, not by hand.
