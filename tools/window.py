"""Read one window of the lab's Prometheus: each objective's error ratio and burn rate, and the
counts our documents quote (complaints, triage outcomes, sent back, deadlines met and missed, drafts).

    python tools/window.py "2026-12-22 01:20:32" 1946s        # the window ends at that UTC time
    PORT=9190 python tools/window.py "2026-12-22 01:45:46" 485s

A deadline is counted when it arrives, 15 minutes after its complaint: the deadlines of the complaints
received in a window are read on the same window moved 15 minutes later."""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "slo"))
from slos import SLOS  # noqa: E402
PORT = os.environ.get("PORT", "9090")
end = datetime.strptime(sys.argv[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
w = sys.argv[2]
secs = int(w[:-1]) * {"m": 60, "s": 1, "h": 3600}[w[-1]]
def q(expr):
    url = "http://localhost:" + PORT + "/api/v1/query?" + urllib.parse.urlencode({"query": expr, "time": end})
    res = json.load(urllib.request.urlopen(url, timeout=10))["data"]["result"]
    return {",".join(v for k, v in sorted(s["metric"].items()) if k != "__name__") or "_": float(s["value"][1]) for s in res}
print(f"window {w} ending {sys.argv[1]} UTC")
for s in SLOS:
    r = q(s["error_ratio"].replace("{{", "{").replace("}}", "}").replace("{w}", w))
    v = r.get("_")
    print(f"  {s['name']:18} objective {s['objective']:<6} error ratio {v if v is None else round(v, 5)}  burn {None if v is None else round(v / (1 - s['objective']), 2)}")
T = {
 "complaints received": 'sum(increase(http_requests_total{service="gateway",route="/complaints"}[W]))',
 "triage outcomes": 'sum by (outcome) (increase(triage_outcomes_total[W]))',
 "triage attempts": 'sum by (result) (increase(triage_attempts_total[W]))',
 "sent back": 'sum(increase(routing_sent_back_total[W]))',
 "desk rerouted": 'sum(increase(dispatch_rerouted_total[W]))',
 "drafts": 'sum by (source) (increase(drafts_total[W]))',
 "deadlines": 'sum by (psd2, result) (increase(complaint_deadlines_total[W]))',
 "llm calls": 'sum by (service, outcome) (increase(llm_requests_total[W]))',
 "llm usd": 'sum by (service) (increase(llm_cost_usd_total[W]))',
 "desk queue max": 'max_over_time(dispatch_queue_depth[W])',
 "triage queue max": 'max_over_time(triage_queue_depth[W])',
 "draft p50": 'histogram_quantile(0.5, sum by (le) (rate(http_request_duration_seconds_bucket{service="drafter",route="/drafts"}[W])))',
 "draft p95": 'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{service="drafter",route="/drafts"}[W])))',
 "triage p95": 'histogram_quantile(0.95, sum by (le) (rate(complaint_triage_seconds_bucket[W])))',
 "triaged within 60s": 'sum(increase(complaint_triage_seconds_bucket{le="60.0"}[W]))',
 "batch runs": 'sum by (outcome) (increase(batch_runs_total[W]))',
}
for k, e in T.items():
    r = q(e.replace("W", w))
    r = {a: round(b, 3) for a, b in r.items()}
    print(f"  {k:20} {r.get('_', r) if list(r) == ['_'] else r}", end="")
    if list(r) == ["_"] and k in ("complaints received", "sent back"): print(f"   = {r['_'] / secs:.3f}/s  {r['_'] / secs * 60:.1f}/min", end="")
    print()
for k, e in {"triage failed outcomes": 'sum(increase(triage_outcomes_total{outcome="failed"}[W]))',
             "not triaged within 60s": 'sum(increase(http_requests_total{service="gateway",route="/complaints"}[W])) - sum(increase(complaint_triage_seconds_bucket{le="60.0"}[W]))',
             "drafts over 5s": 'sum(increase(http_request_duration_seconds_count{service="drafter",route="/drafts"}[W])) - sum(increase(http_request_duration_seconds_bucket{service="drafter",route="/drafts",le="5.0"}[W]))',
             "drafts all": 'sum(increase(http_request_duration_seconds_count{service="drafter",route="/drafts"}[W]))',
             "llm call p95 by service": 'histogram_quantile(0.95, sum by (service, le) (rate(llm_request_duration_seconds_bucket[W])))',
             "triage p50": 'histogram_quantile(0.5, sum by (le) (rate(complaint_triage_seconds_bucket[W])))',
             }.items():
    r = q(e.replace("W", w)); print(f"  {k:24} { {a: round(b, 3) for a, b in r.items()} }")
