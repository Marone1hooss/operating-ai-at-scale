"""Put back on triage's queue the complaints triage could not read.

    docker compose exec gateway python -m lab.retriage          # count them
    docker compose exec gateway python -m lab.retriage requeue  # queue them again

When the LLM provider cannot be reached, triage marks the complaint
`triage_failed` and stops there (lab/triage.py): the complaint sits in no
queue, no team and no desk ever sees it, and its 15-day clock keeps running.
This is the repair in our runbook `docs/runbooks/llm-unreachable.md`: run
every two minutes while the provider refuses part of the calls, or once it
can be reached again.

A complaint queued again is triaged like a new one, but its clock is not
reset: `received_at` and `due_at` are left as the gateway wrote them, so the
time it lost still counts against `triaged-in-time` and its legal deadline.
"""

import sys

from lab.common import REDIS


def failed() -> list[tuple[float, str]]:
    """Every complaint left at `triage_failed`, oldest first."""
    found = []
    # SCAN walks the keys in small batches: it never blocks Redis the way
    # KEYS would on a few thousand complaints.
    for key in REDIS.scan_iter(match="complaint:*", count=500):
        status, received = REDIS.hmget(key, "status", "received_at")
        if status == "triage_failed":
            found.append((float(received), key.split(":", 1)[1]))
    # Oldest first: the complaint nearest its deadline is triaged first.
    return sorted(found)


def main(args: list[str]) -> None:
    waiting = failed()
    if args == ["requeue"]:
        for _, complaint_id in waiting:
            # Back to "received" before it is queued, so that a second run of
            # this command cannot queue the same complaint twice.
            REDIS.hset(f"complaint:{complaint_id}", "status", "received")
            REDIS.rpush("queue:triage", complaint_id)
        print(f"{len(waiting)} complaints put back on queue:triage")
    elif not args:
        print(f"{len(waiting)} complaints at triage_failed")
    else:
        sys.exit("usage: python -m lab.retriage [requeue]")


if __name__ == "__main__":
    main(sys.argv[1:])
