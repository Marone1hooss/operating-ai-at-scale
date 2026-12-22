"""Run one scripted rehearsal on a lab and log everything with UTC times.

    python tools/rehearse.py <scenario> <lab dir> <prometheus port> <out.jsonl> ["YYYY-mm-dd HH:MM:SS"]

The script plays the engineer on call: it turns a fault on, waits for the page, then takes the
runbook's steps after fixed human delays (two minutes to acknowledge), so that a run can be repeated.
Every action, every alert that starts or stops and a sample of the key figures every 15 seconds go to
the .jsonl file. The optional last argument is a UTC start time (a lab must be 70 minutes old).

Scenarios, and the runs of 2026-12-22 they produced:
    triage-v2            docs/runbooks/triage-v2.md
    llm-slow             docs/runbooks/llm-slow.md, as first written (level 2, then level 3)
    llm-overloaded       docs/runbooks/llm-unreachable.md, as first written (level 3 after the page)
    outage-requeue       llm-unreachable.md as it is now, provider unreachable (wait, level 2, requeue)
    overloaded-requeue   llm-unreachable.md as it is now, provider refusing (level 1, requeue every 2 min)
    chaos                docs/chaos/001-provider-unreachable.md
    incident             docs/postmortems/2026-12-22-provider-overload.md
"""
import json, subprocess, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
scenario, lab, pport, out = sys.argv[1:5]
start_at = sys.argv[5] if len(sys.argv) > 5 else None
F = "docker compose exec -T gateway python -m lab.faults "
R = "docker compose exec -T gateway python -m lab.retriage"
def utc(t=None): return datetime.fromtimestamp(t or time.time(), timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
log_f = open(out, "a", encoding="utf-8")
def log(kind, **kw):
    rec = {"utc": utc(), "kind": kind, **kw}
    log_f.write(json.dumps(rec) + "\n"); log_f.flush()
    print(json.dumps(rec), flush=True)
def sh(cmd, note):
    r = subprocess.run(cmd, shell=True, cwd=lab, capture_output=True, text=True, timeout=120)
    o = (r.stdout + r.stderr).strip()
    log("action", cmd=cmd.replace("docker compose exec -T gateway python -m ", ""), note=note, out=o[-400:])
    return o
def prom(expr):
    try:
        url = f"http://localhost:{pport}/api/v1/query?" + urllib.parse.urlencode({"query": expr})
        r = json.load(urllib.request.urlopen(url, timeout=10))["data"]["result"]
        return {",".join(v for k, v in sorted(s["metric"].items()) if k not in ("__name__", "instance", "job")) or "_": round(float(s["value"][1]), 4) for s in r}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:80]}
def one(expr):
    r = prom(expr); return r.get("_")
def firing():
    try:
        r = json.load(urllib.request.urlopen(f"http://localhost:{pport}/api/v1/alerts", timeout=10))["data"]["alerts"]
        return {f'{a["labels"].get("slo")}|{a["labels"]["alertname"]}|{a["labels"].get("severity")}' for a in r if a["state"] == "firing"}
    except Exception:  # noqa: BLE001
        return None
M = {
 "received_pm": 'sum(rate(http_requests_total{service="gateway",route="/complaints"}[1m]))*60',
 "outcomes_pm": 'sum by (outcome) (rate(triage_outcomes_total[1m]))*60',
 "sent_back_pm": 'sum(rate(routing_sent_back_total[1m]))*60',
 "triage_queue": 'max(triage_queue_depth)', "desk_queue": 'max(dispatch_queue_depth)',
 "level": 'max(degradation_level)',
 "triage_p95_s": 'histogram_quantile(0.95, sum by (le) (rate(complaint_triage_seconds_bucket[1m])))',
 "draft_p50_s": 'histogram_quantile(0.5, sum by (le) (rate(http_request_duration_seconds_bucket{service="drafter",route="/drafts"}[1m])))',
 "draft_p95_s": 'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{service="drafter",route="/drafts"}[1m])))',
 "drafts_pm": 'sum by (source) (rate(drafts_total[1m]))*60',
 "llm_pm": 'sum by (service, outcome) (rate(llm_requests_total[1m]))*60',
 "er_5m": 'slo:error_ratio{window="5m"}', "er_1h": 'slo:error_ratio{window="1h"}',
 "deadlines_total": 'sum by (psd2, result) (complaint_deadlines_total)',
 "outcomes_total": 'sum by (outcome) (triage_outcomes_total)',
}
state = {"alerts": set(), "last_sample": 0.0, "first": {}}
def tick():
    """Called every 5 s: log alert changes, and a sample every 15 s."""
    now = firing()
    if now is not None:
        for a in sorted(now - state["alerts"]):
            log("alert_fired", alert=a); state["first"].setdefault(a, time.time())
        for a in sorted(state["alerts"] - now): log("alert_resolved", alert=a)
        state["alerts"] = now
    if time.time() - state["last_sample"] >= 15:
        state["last_sample"] = time.time()
        log("sample", **{k: prom(e) for k, e in M.items()})
def wait(seconds=None, until=None, timeout=3600, why=""):
    """Keep ticking for `seconds`, or until `until()` is true. Returns True if the condition came."""
    t = time.time()
    while True:
        tick()
        if seconds is not None and time.time() - t >= seconds: return True
        if until is not None and until(): return True
        if time.time() - t >= timeout:
            log("timeout", why=why); return False
        time.sleep(5)
def page_on(*slos):
    return lambda: any(a.split("|")[0] in slos and a.endswith("|page") for a in state["alerts"])
def no_page_on(*slos):
    return lambda: not page_on(*slos)()
if start_at:
    t = datetime.strptime(start_at, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    time.sleep(max(0, t - time.time()))
log("start", scenario=scenario, lab=lab, already_firing=sorted(firing() or []))
sh(F + "list", "state before the rehearsal")
wait(seconds=60)                                             # one minute of normal operation on record

if scenario == "triage-v2":
    sh(F + "on triage-v2", "INJECT: the release")
    wait(until=page_on("reached-a-team"), timeout=1200, why="no page on reached-a-team")
    log("step", what="page received; two minutes to acknowledge and run the first check")
    wait(seconds=120)
    sh(F + "list", "FIRST CHECK: what was released")
    sh(F + "off triage-v2", "ROLLBACK")
    wait(until=lambda: (one('sum(rate(triage_outcomes_total{outcome="unassigned"}[1m]))') or 0) == 0, timeout=300, why="unassigned not back to 0")
    log("step", what="unassigned per minute back to 0 (1m rate)")
    wait(until=lambda: (one('max(dispatch_queue_depth)') or 0) == 0, timeout=1800, why="desk queue not drained")
    log("step", what="desk queue back to 0")
    wait(until=no_page_on("reached-a-team", "desk-queue-short"), timeout=2400, why="pages still firing")
    log("step", what="no page left on reached-a-team or desk-queue-short")

elif scenario == "llm-overloaded":
    sh(F + "on llm-overloaded", "INJECT: the provider refuses 30% of calls")
    wait(until=page_on("triaged-in-time"), timeout=3000, why="no page on triaged-in-time")
    log("step", what="page received (or timeout); two minutes to acknowledge and run the first check")
    wait(seconds=120)
    sh(F + "list", "FIRST CHECK: is it us or the provider")
    sh(R, "FIRST CHECK: complaints stranded so far")
    sh(F + "level 3", "DEGRADE: keyword rules, no LLM call from triage")
    wait(seconds=30)
    sh(R + " requeue", "REPAIR: put the stranded complaints back on triage's queue")
    wait(seconds=30)
    sh(R, "VERIFY: none left")
    wait(seconds=180)
    sh(F + "off llm-overloaded", "the provider recovers (status page green)")
    wait(seconds=60)
    sh(F + "level 1", "EXIT: back to full service")
    wait(seconds=300)
    sh(R, "VERIFY after five minutes at level 1: none stranded")
    wait(until=lambda: (one('max(dispatch_queue_depth)') or 0) == 0, timeout=2400, why="desk queue not drained")
    log("step", what="desk queue back to 0")

elif scenario == "llm-slow":
    sh(F + "on llm-slow", "INJECT: the provider answers eight times slower")
    wait(until=page_on("drafts-fast", "triaged-in-time"), timeout=1500, why="no page on drafts-fast or triaged-in-time")
    log("step", what="page received (or timeout); two minutes to acknowledge and run the first check")
    wait(seconds=120)
    sh(F + "list", "FIRST CHECK: is it us or the provider")
    q = one('max(triage_queue_depth)') or 0
    log("step", what="FIRST CHECK: triage queue", triage_queue=q)
    sh(F + "level 2", "DEGRADE: template drafts, agents stop waiting")
    wait(seconds=90)
    q2 = one('max(triage_queue_depth)') or 0
    log("step", what="triage queue 90 s after level 2", triage_queue=q2)
    if q2 > 50:
        sh(F + "level 3", "DEGRADE further: the triage queue is over 50 and triage is late")
        wait(until=lambda: (one('max(triage_queue_depth)') or 0) == 0, timeout=600, why="triage queue not drained at level 3")
        log("step", what="triage queue back to 0 at level 3")
    wait(seconds=240)
    sh(F + "off llm-slow", "the provider recovers (status page green)")
    wait(seconds=60)
    sh(F + "level 1", "EXIT: back to full service")
    wait(seconds=300)
    wait(until=lambda: (one('max(dispatch_queue_depth)') or 0) == 0 and (one('max(triage_queue_depth)') or 0) == 0, timeout=2400, why="queues not drained")
    log("step", what="both queues back to 0")
elif scenario == "incident":
    # Two causes at once: the desk at half staff, then the provider refusing 30% of calls.
    sh(F + "on dispatch-short", "CONDITION: the dispatch desk is at half staff this morning")
    wait(seconds=300)
    sh(F + "on llm-overloaded", "CAUSE: the provider refuses 30% of calls")
    wait(until=page_on("triaged-in-time"), timeout=3000, why="no page on triaged-in-time")
    log("step", what="page received (or timeout); two minutes to acknowledge and run the first check")
    wait(seconds=120)
    sh(F + "list", "runbook llm-unreachable, first check: is it us or the provider")
    sh(R, "runbook llm-unreachable, first check: complaints stranded so far")
    sh(F + "level 3", "runbook llm-unreachable, degradation: keyword rules")
    wait(seconds=30)
    sh(R + " requeue", "runbook llm-unreachable: put the stranded complaints back on triage's queue")
    wait(seconds=30)
    sh(R, "verify: none left")
    wait(until=page_on("desk-queue-short"), timeout=600, why="no page on desk-queue-short within 10 minutes of level 3")
    log("step", what="page on desk-queue-short (or 10 minutes); the desk lead is told, as the charter says")
    wait(seconds=180)
    sh(F + "off dispatch-short", "the desk lead calls the missing staff back: the desk is at full staff")
    wait(seconds=120)
    sh(F + "off llm-overloaded", "the provider recovers (status page green)")
    wait(seconds=60)
    sh(F + "level 1", "runbook llm-unreachable, exit: back to full service")
    wait(seconds=300)
    sh(R, "verify after five minutes at level 1: none stranded")
    wait(until=lambda: (one('max(dispatch_queue_depth)') or 0) == 0, timeout=3600, why="desk queue not drained")
    log("step", what="desk queue back to 0")
    wait(seconds=960)                                        # the last affected complaints reach their deadline
elif scenario == "chaos":
    # docs/chaos/001: the provider unreachable for eight minutes, handled with runbooks/llm-unreachable.md.
    desk = lambda: (one('max(dispatch_queue_depth)') or 0)
    aborted = {"why": None}
    def hold(seconds):
        """Wait, watching the abort condition. True if the experiment has to stop."""
        if aborted["why"]: return True
        if wait(until=lambda: desk() > 300, timeout=seconds, why="") and desk() > 300:
            aborted["why"] = f"desk queue {desk()} above 300"; log("abort", why=aborted["why"]); return True
        return False
    log("steady_state", triaged_in_time_1h=prom('1 - slo:error_ratio{slo="triaged-in-time",window="1h"}'),
        answered_in_time_1h=prom('1 - slo:error_ratio{slo="answered-in-time",window="1h"}'),
        desk_queue=desk(), stranded=sh(R, "steady state: complaints at triage_failed"))
    t_inject = time.time()
    sh("docker compose stop llm", "INJECT: the provider cannot be reached")
    paged = wait(until=page_on("triaged-in-time"), timeout=300, why="no page on triaged-in-time within 5 minutes")
    if not paged:
        aborted["why"] = "no page within 5 minutes"; log("abort", why=aborted["why"])
    else:
        log("step", what="page received; two minutes to acknowledge and run the first check", seconds_after_injection=round(time.time() - t_inject))
        hold(120)
        sh("docker compose ps llm --all", "FIRST CHECK: is the provider up")
        sh(R, "FIRST CHECK: complaints stranded so far")
        sh(F + "level 3", "DEGRADE: keyword rules, no LLM call from triage")
        hold(30)
        sh(R + " requeue", "REPAIR: put the stranded complaints back on triage's queue")
        hold(60)
        left = sh(R, "VERIFY one minute after the requeue: none left")
        if not left.startswith("0 "):
            aborted["why"] = "complaints still at triage_failed one minute after the requeue"; log("abort", why=aborted["why"])
        hold(max(0, t_inject + 480 - time.time()))
    sh("docker compose start llm", "the provider is back (eight minutes after the injection, or the abort)")
    wait(seconds=60)
    sh(F + "level 1", "EXIT: back to full service")
    wait(seconds=300)
    sh(R, "VERIFY after five minutes at level 1: none stranded")
    wait(until=lambda: desk() == 0, timeout=3600, why="desk queue not drained")
    log("step", what="desk queue back to 0")
    wait(seconds=max(0, t_inject + 480 + 1020 - time.time()))    # the outage's complaints reach their 15-day deadline
    log("result_inputs", inject_utc=utc(t_inject), aborted=aborted["why"])
elif scenario == "outage-requeue":
    # The revised runbook: no level 3. Level 2 for the agents, wait for the provider, then requeue.
    desk = lambda: (one('max(dispatch_queue_depth)') or 0)
    wait(until=lambda: desk() == 0, timeout=1800, why="desk queue not empty before the injection")
    wait(seconds=120)
    log("steady_state", triaged_in_time_1h=prom('1 - slo:error_ratio{slo="triaged-in-time",window="1h"}'),
        desk_queue=desk(), stranded=sh(R, "steady state: complaints at triage_failed"))
    t_inject = time.time()
    sh("docker compose stop llm", "INJECT: the provider cannot be reached")
    wait(until=page_on("triaged-in-time"), timeout=300, why="no page on triaged-in-time within 5 minutes")
    log("step", what="page received (or timeout); two minutes to acknowledge and run the first check", seconds_after_injection=round(time.time() - t_inject))
    wait(seconds=120)
    sh("docker compose ps llm --all", "FIRST CHECK: is the provider up")
    sh(R, "FIRST CHECK: complaints stranded so far")
    sh(F + "level 2", "DEGRADE: template drafts only; triage keeps failing and is NOT moved to the rules")
    wait(seconds=max(0, t_inject + 480 - time.time()))
    sh(R, "just before the provider returns: complaints stranded")
    sh("docker compose start llm", "the provider is back, eight minutes after the injection")
    wait(seconds=20)
    sh(R + " requeue", "REPAIR: put the stranded complaints back on triage's queue")
    t_requeue = time.time()
    wait(until=lambda: (one('max(triage_queue_depth)') or 0) == 0, timeout=900, why="triage queue not drained after the requeue")
    log("step", what="triage queue back to 0 after the requeue", seconds=round(time.time() - t_requeue))
    sh(R, "VERIFY: none left")
    sh(F + "level 1", "EXIT: back to full service")
    wait(seconds=300)
    sh(R, "VERIFY after five minutes at level 1: none stranded")
    wait(seconds=max(0, t_inject + 480 + 1080 - time.time()))    # the outage's complaints reach their 15-day deadline
    log("result_inputs", inject_utc=utc(t_inject))
elif scenario == "overloaded-requeue":
    # The revised runbook for a provider that refuses part of the calls: stay at level 1,
    # act on the ticket (measured 6 min 17 s after the start), requeue every two minutes.
    t_inject = time.time()
    sh(F + "on llm-overloaded", "INJECT: the provider refuses 30% of calls")
    wait(seconds=377)
    log("step", what="6 min 17 s after the start: the delay at which the ticket fired in the first rehearsal; the engineer acts on it")
    sh(F + "list", "FIRST CHECK: is it us or the provider")
    for i in range(6):
        sh(R, f"pass {i + 1}: complaints stranded")
        sh(R + " requeue", f"pass {i + 1}: REPAIR, at level 1, the provider still refusing 30% of calls")
        wait(seconds=120)
    sh(F + "off llm-overloaded", "the provider recovers (status page green)")
    wait(seconds=30)
    sh(R + " requeue", "last pass, the provider answering")
    wait(seconds=60)
    sh(R, "VERIFY: none left")
    log("step", what="end of the fault", inject_utc=utc(t_inject))
    wait(seconds=1000)                                       # the fault's complaints reach their deadline
    sh(R, "VERIFY at the end: none stranded")
    log("result_inputs", inject_utc=utc(t_inject))
else:
    sys.exit("unknown scenario")
wait(seconds=120)
log("end", still_firing=sorted(state["alerts"]), first_fired={a: utc(t) for a, t in state["first"].items()})
