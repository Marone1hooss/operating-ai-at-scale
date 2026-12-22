"""Build grafana/dashboards/observability.json: the dashboard an incident starts from.

    python grafana/observability.py

Five rows, in the order the questions come in an incident (docs/dashboard.md):
the objectives, the golden signals per service, the LLM, the queues, the
telemetry itself. Row 1 reads the objectives from slo/slos.py, so it follows
them when they change. Edit this file, not the JSON: the next build
overwrites it. Grafana loads the JSON at start, in the folder "Lab".
"""

import json
import sys
from pathlib import Path
from urllib.parse import quote

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB / "slo"))
from slos import SLOS  # noqa: E402  (the objectives: the one file that defines them)

PROM = {"type": "prometheus", "uid": "prometheus"}


def explore(uid: str, query: str) -> str:
    """A link to Grafana's Explore page on Tempo or Loki, over the dashboard's
    own time range, with the query already typed: the second click is a
    complaint, not another graph."""
    q = {"refId": "A", "datasource": {"type": uid, "uid": uid}}
    if uid == "tempo":
        q.update(queryType="traceql", query=query, limit=50)
    else:
        q.update(expr=query, queryType="range")
    panes = {"a": {"datasource": uid, "queries": [q], "range": {"from": "${__from}", "to": "${__to}"}}}
    return "/explore?schemaVersion=1&orgId=1&panes=" + quote(json.dumps(panes, separators=(",", ":")), safe="${}")


def panel(kind, title, why, targets, x, y, w, h, unit=None, link=None, **defaults):
    """One panel. `why` is shown under the (i) of the panel: the question it
    answers. `link` is (title, url) to the traces or logs behind the graph."""
    p = {
        "type": kind, "title": title, "description": why,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "datasource": PROM,
        "targets": [{"refId": chr(65 + i), "expr": expr, "legendFormat": legend}
                    for i, (expr, legend) in enumerate(targets)],
        "fieldConfig": {"defaults": dict(defaults), "overrides": []},
        "options": {},
    }
    if unit:
        p["fieldConfig"]["defaults"]["unit"] = unit
    if link:
        p["links"] = [{"title": link[0], "url": link[1], "targetBlank": True}]
    return p


def steps(*pairs):
    return {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in pairs]}


def dashboard() -> dict:
    panels, y = [], 0

    def row(title):
        nonlocal y
        panels.append({"type": "row", "title": title, "collapsed": False,
                       "gridPos": {"x": 0, "y": y, "w": 24, "h": 1}})
        y += 1

    # ------------------------------------------------------------ row 1
    row("1. The objectives: are we failing anyone, and how fast?")
    headline = [s for s in SLOS if s["headline"]]
    for i, slo in enumerate(headline):
        panels.append(panel(
            "stat", slo["name"],
            f"{slo['description']}. Objective {slo['objective']:.1%}; the figure is the last hour. "
            "Red under the objective.",
            [(f'1 - slo:error_ratio{{slo="{slo["name"]}",window="1h"}}', "")],
            # Three decimals for a 99.9% objective: 99.90% in red would read as a rounding trick.
            i * 4, y, 4, 5, "percentunit", decimals=3 if slo["objective"] >= 0.999 else 2,
            thresholds=steps((None, "red"), (slo["objective"], "green"))))
    panels.append(panel(
        "timeseries", "Burn rate of every objective, last 5 minutes",
        "How fast each of the nine objectives spends its budget: 1 is the pace that uses exactly "
        "the budget in 30 days, 14.4 is the fast page's threshold. The one that leaves the floor "
        "first names the incident.",
        [('slo:error_ratio{window="5m"} / on (slo) group_left () (1 - slo:objective)', "{{slo}}")],
        16, y, 8, 5, None,
        custom={"thresholdsStyle": {"mode": "line"}, "axisSoftMin": 0, "axisSoftMax": 20},
        thresholds=steps((None, "transparent"), (14.4, "red"))))
    y += 5

    # ------------------------------------------------------------ row 2
    row("2. The golden signals, per service: which service?")
    panels.append(panel(
        "timeseries", "Latency, 95th percentile",
        "Which service slowed down. The drafter's line is what an agent waits for.",
        [("histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[1m])))",
          "{{service}}")],
        0, y, 6, 7, "s"))
    panels.append(panel(
        "timeseries", "Triage: receipt to routing, 95th percentile",
        "The time a complaint waits before a team has it: the queue and the LLM call together. "
        "The link opens the traces of the complaints routed after 30 s, each with its queue wait.",
        [("histogram_quantile(0.95, sum by (le) (rate(complaint_triage_seconds_bucket[1m])))", "receipt to routing")],
        6, y, 6, 7, "s",
        link=("Traces: complaints routed after 30 s", explore("tempo", "{ span.triage.seconds_since_receipt > 30.0 }")),
        custom={"thresholdsStyle": {"mode": "line"}}, thresholds=steps((None, "transparent"), (60, "red"))))
    panels.append(panel(
        "timeseries", "Traffic, requests per second",
        "Is work arriving at all, and at which service does it stop.",
        [('sum by (service) (rate(http_requests_total{route!="unmatched"}[1m]))', "{{service}}")],
        12, y, 6, 7, "reqps"))
    panels.append(panel(
        "timeseries", "Errors, share of requests",
        "Server errors (5xx) per service: a service that answers, but wrongly.",
        # `or ... * 0`: a service with no error at all still gets a line, at zero.
        [('sum by (service) (rate(http_requests_total{code=~"5.."}[1m]) or rate(http_requests_total{route!="unmatched"}[1m]) * 0) '
          '/ sum by (service) (rate(http_requests_total{route!="unmatched"}[1m]))', "{{service}}")],
        18, y, 6, 7, "percentunit", custom={"axisSoftMin": 0, "axisSoftMax": 0.05}))
    y += 7

    # ------------------------------------------------------------ row 3
    row("3. The LLM: is it the model?")
    panels.append(panel(
        "timeseries", "LLM calls by outcome, per second",
        "ok, http_529 (overloaded), connection_error (timeout or unreachable): is the provider "
        "refusing, slow, or gone.",
        [("sum by (service, outcome) (rate(llm_requests_total[1m]))", "{{service}} {{outcome}}")],
        0, y, 6, 7, "reqps"))
    panels.append(panel(
        "timeseries", "LLM call time, retries included, 95th percentile",
        "One call from our code can be three requests to the provider: this is what our code waited. "
        "The link opens the slow calls' traces.",
        [("histogram_quantile(0.95, sum by (service, le) (rate(llm_request_duration_seconds_bucket[1m])))",
          "{{service}}")],
        6, y, 6, 7, "s",
        link=("Traces: LLM calls over 2 s", explore("tempo", '{ name = "messages.create" && duration > 2s }'))))
    panels.append(panel(
        "timeseries", "Complaints triage gave up on, per minute",
        "OUR PANEL. A complaint whose LLM call failed after the SDK's retries is marked "
        "triage_failed and is in no queue: nobody will read it until `python -m lab.retriage "
        "requeue` is run (runbooks/llm-unreachable.md). Any value above 0 is work to repair. "
        "The link lists them, one log line each, with its complaint id and trace.",
        [('(sum(rate(triage_outcomes_total{outcome="failed"}[1m])) or vector(0)) * 60', "failed, per minute")],
        12, y, 6, 7, None,
        link=("Logs: triage failed", explore("loki", '{service_name="triage"} |= "triage failed"')),
        custom={"fillOpacity": 30, "axisSoftMin": 0, "axisSoftMax": 5},
        color={"mode": "fixed", "fixedColor": "red"}))
    panels.append(panel(
        "timeseries", "Drafts by source, per minute",
        "llm or template: the template means the drafter's LLM call failed or timed out, or the "
        "platform is at level 2 or more. The link lists the template drafts.",
        [("sum by (source) (rate(drafts_total[5m])) * 60", "{{source}}")],
        18, y, 6, 7, None,
        link=("Logs: drafts from the template", explore("loki", '{service_name="drafter"} |= "draft written" | source="template"'))))
    y += 7
    panels.append(panel(
        "timeseries", "Why replies stopped",
        "end_turn is a complete answer; max_tokens is one cut off, which then fails validation.",
        [("sum by (service, reason) (rate(llm_stop_reasons_total[1m]))", "{{service}} {{reason}}")],
        0, y, 8, 6, "reqps"))
    panels.append(panel(
        "timeseries", "Triage answers failing validation, share",
        "The input-validity objective's raw signal (valid-triage, 99%).",
        [('(sum(rate(triage_attempts_total{result="invalid"}[5m])) or vector(0)) / sum(rate(triage_attempts_total[5m]))',
          "invalid")],
        8, y, 8, 6, "percentunit", custom={"axisSoftMin": 0, "axisSoftMax": 0.05}))
    panels.append(panel(
        "stat", "LLM cost, USD per hour (simulated)",
        "Halves at level 2 (no draft calls), zero at level 3.",
        [("sum(rate(llm_cost_usd_total[15m])) * 3600", "")],
        16, y, 4, 6, "currencyUSD", decimals=2, thresholds=steps((None, "blue"))))
    panels.append(panel(
        "stat", "Degradation level",
        "1 full service, 2 template drafts, 3 keyword rules, 4 everything to the desk (docs/degradation.md).",
        [("max(degradation_level)", "")],
        20, y, 4, 6, None, thresholds=steps((None, "green"), (2, "orange"), (3, "red"))))
    y += 6

    # ------------------------------------------------------------ row 4
    row("4. The queues: where is work waiting?")
    panels.append(panel(
        "timeseries", "Triage queue and dispatch desk queue",
        "Complaints waiting for the LLM, and complaints waiting for a person. The desk's line is "
        "red above 50, the limit of the desk-queue-short objective.",
        [("max(triage_queue_depth)", "triage queue"), ("max(dispatch_queue_depth)", "dispatch desk")],
        0, y, 7, 7, None,
        custom={"thresholdsStyle": {"mode": "line"}}, thresholds=steps((None, "transparent"), (50, "red"))))
    panels.append(panel(
        "timeseries", "Sent back by a team, and unassigned, per minute",
        "What feeds the desk: complaints a team says are not theirs (routed-right) and complaints "
        "with no team (reached-a-team). The desk re-routes 12 a minute.",
        [("sum(rate(routing_sent_back_total[5m])) * 60", "sent back"),
         ('(sum(rate(triage_outcomes_total{outcome=~"unassigned|dispatch"}[5m])) or vector(0)) * 60', "unassigned or to the desk"),
         ("sum(rate(dispatch_rerouted_total[5m])) * 60", "re-routed by the desk")],
        7, y, 7, 7, None,
        link=("Logs: complaints sent back", explore("loki", '{service_name="world"} |= "complaint sent back"'))))
    panels.append(panel(
        "stat", "Desk backlog, in minutes of desk work",
        "OUR PANEL. The desk's queue divided by what the desk re-routed per minute over the last "
        "five: how long a complaint sent to the desk now will wait there. One minute is one "
        "business day of the 15 a complaint has. Orange at 3, red at 10, since the post-mortem "
        "of 2026-12-22: it read 16 two and a half minutes after the switch to level 3, six "
        "minutes before the desk's page, and was still orange (docs/postmortems/).",
        [("max(dispatch_queue_depth) / clamp_min(sum(rate(dispatch_rerouted_total[5m])) * 60, 1)", "")],
        14, y, 4, 7, "m", decimals=0, thresholds=steps((None, "green"), (3, "orange"), (10, "red"))))
    panels.append(panel(
        "timeseries", "Deadlines missed, per minute",
        "OUR PANEL, added after the post-mortem of 2026-12-22. Complaints whose 15 days ended "
        "without an answer, payment products apart (the legal deadline). Row 1 gives the share "
        "over an hour; this gives the minute the misses begin and end, 15 days after their "
        "cause: the bill, not the alarm. The link lists the late answers, each with its trace: "
        "the trace shows where the days went.",
        [('sum(rate(complaint_deadlines_total{result="breached",psd2="yes"}[1m])) * 60', "payment products (legal deadline)"),
         ('sum(rate(complaint_deadlines_total{result="breached",psd2="no"}[1m])) * 60', "other products")],
        18, y, 6, 7, None,
        link=("Logs: complaints answered after their deadline",
              explore("loki", '{service_name="world"} |= "complaint answered" | within_deadline="no"'))))
    y += 7

    # ------------------------------------------------------------ row 5
    row("5. The telemetry itself: what does it cost, and is it working?")
    panels.append(panel(
        "timeseries", "Spans into and out of the collector, per second",
        "In and out should match, per exporter (Phoenix gets the LLM spans only). Out falling "
        "under in means traces are being lost; both at zero means the services stopped sending.",
        [("sum(rate(otelcol_receiver_accepted_spans[1m]))", "received"),
         ("sum by (exporter) (rate(otelcol_exporter_sent_spans[1m]))", "sent to {{exporter}}")],
        0, y, 10, 6, None))
    panels.append(panel(
        "stat", "Tempo's intake, GB per day at this pace",
        "What the trace store receives, from its own counter. The figure ADR 0002 decides on.",
        [("sum(rate(tempo_distributor_bytes_received_total[15m])) * 86400", "")],
        10, y, 7, 6, "decbytes", decimals=2, thresholds=steps((None, "blue"))))
    panels.append(panel(
        "timeseries", "Series Prometheus holds",
        "A label with one value per complaint shows here as a line that climbs and never comes "
        "down (the lecture's incident 4).",
        [("prometheus_tsdb_head_series", "series")],
        17, y, 7, 6, None))

    return {
        "title": "Complaint platform: observability",
        "uid": "platform-observability",
        "schemaVersion": 41,
        "time": {"from": "now-1h", "to": "now"},
        "refresh": "10s",
        "panels": panels,
        "tags": ["generated"],
        "links": [{"title": "The objectives in full (lesson 1's dashboard)", "url": "/d/platform-slos", "type": "link"}],
        "description": "GENERATED by grafana/observability.py. Edit that file, then rebuild. docs/dashboard.md says what each row is for.",
    }


if __name__ == "__main__":
    out = LAB / "grafana" / "dashboards" / "observability.json"
    out.write_text(json.dumps(dashboard(), indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(LAB)}")
