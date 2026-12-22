# Runbook: a triage prompt release sends complaints to no team

A new triage prompt names products the routing table does not know (the
`triage-v2` switch: the regulator's 2023 category names). The LLM's answers
are valid; a quarter of them lead to no team.

Every figure below comes from the rehearsal of 2026-12-22 (last section).

## Detection

| What fires | On which objective | After the release |
|---|---|---|
| ticket (`SLOBurn1x`) | `reached-a-team` (99.9%) | 30 s |
| **slow page (`SLOBurn6x`)** | `reached-a-team` | **1 min 47 s** |
| **fast page (`SLOBurn14_4x`)** | `reached-a-team` | **3 min 15 s** |
| ticket | `desk-queue-short` (99%) | 2 min 59 s |
| slow page, then fast page | `desk-queue-short` | 7 min 3 s, 11 min 4 s: after the rollback, while the desk was still emptying its queue |

Count on the fast page, at about three minutes. The slow page came first
only because the lab was 71 minutes old: its "six hours" held 71 minutes.
On a platform with six full hours behind it, a quarter of complaints
unassigned crosses the slow page's threshold after about eight minutes.

**What it looks like** on the dashboard
[*Complaint platform: observability*](../dashboard.md): row 1,
`reached-a-team` red and its burn rate far above the others (254 times the
sustainable rate during the fault); row 4, *Sent back by a team, and
unassigned* leaves zero, and the desk's queue climbs by about 20 a minute.
`valid-triage` does not move (0 invalid answers of 482): the answers are
valid for the prompt's own list. That is the signature: **unassigned up,
invalid flat means the prompt and the routing table disagree.**

## First check

What was released to triage in the last hours: the change record
([`change-workflow.md`](../operating-model/change-workflow.md)). In the lab:

    docker compose exec gateway python -m lab.faults list

A prompt release with `reached-a-team` burning needs no further diagnosis.

## Rollback

    docker compose exec gateway python -m lab.faults off triage-v2

Going back to the previous version of anything released in the last seven
days is pre-approved for the engineer on call
([on-call charter](../on-call-charter.md)).

**Verify:** *unassigned per minute* back to 0 within a minute (measured: 61
seconds). The fast page stops about five minutes after the rollback
(4 min 46 s); the slow page only when the fault leaves its 30-minute
window (29 minutes after the rollback). An alert still firing ten minutes
after a rollback is not a failed rollback: read the 5-minute burn rate.

## The work done wrong in between

Nothing is lost, and nothing has to be re-triaged: an unassigned complaint
goes to the dispatch desk, where people re-route it, 12 a minute.

- In 3 min 58 s of the bad prompt, **123 complaints** were left
  unassigned: 121 of the 478 triaged during the fault (25%), and two
  already in flight at the rollback.
- The desk's queue peaked at 79 and was empty 7 min 26 s after the
  rollback.
- **The cost is in the deadlines.** Of the 248 payment-product complaints
  received during the fault, 13 missed their legal deadline (5.3%); in the
  20 minutes before, 11 of 1,191 (0.9%). About eleven customers were
  answered late because of four minutes of a bad prompt.

The incident owner tells the dispatch desk lead at the first page, with the
count; the desk treats unassigned complaints oldest first. Because a legal
deadline was missed, **a post-mortem is due** whatever the budget spent
(here 123 bad events, 2.4% of the 30-day budget of 5,082).

## Re-evaluation or retraining trigger

The names in the new prompt are the regulator's own: the release will come
back, and going back to `v1` for good is not the fix.

- **Before it is released again:** the routing table learns the 2023 names
  (complaints operations, who own the table), and the prompt is evaluated
  on labelled complaints **with the routing table in the loop**. The
  validator alone passed this release.
- **Trigger for a new evaluation, without any release:** the regulator
  publishes a new category list, or `routed-right` spends more than its
  budget two weeks running (teams sending back more than 2%).

## Degradation

None while the rollback works: it takes a second and loses nothing.

If the previous prompt cannot be restored, call the complaints product
owner: **level 3** (keyword rules) is theirs to decide since 2026-12-22
([`degradation.md`](../degradation.md)). It is a choice between two bad
states, and both are measured: the bad prompt left 25% of complaints with
no team and cost 5.3% of payment deadlines in four minutes; the rules send
37% to 49% to the wrong team and cost 27% to 39% of them.

## Last rehearsed

**2026-12-22, 00:51:36 to 01:03:00 UTC**, switch `triage-v2`, on the lab at
commit `3696578` (after the lesson 2 upgrade), started at 23:40 UTC: 71
minutes old, no alert firing before. The runbook's steps were run by a
script: rollback two minutes after the first page.

| UTC | What happened |
|---|---|
| 00:51:36 | `lab.faults on triage-v2` |
| 00:52:06 | ticket on `reached-a-team` |
| 00:53:23 | slow page on `reached-a-team`; two minutes to acknowledge and check |
| 00:54:35 | ticket on `desk-queue-short` (queue 57 and rising) |
| 00:54:51 | fast page on `reached-a-team` |
| 00:55:31 | first check: `lab.faults list` shows `triage-v2` on |
| 00:55:34 | rollback |
| 00:56:35 | unassigned per minute at 0; desk queue 73 |
| 00:58:39 | slow page on `desk-queue-short` (queue about 50, falling) |
| 01:00:20 | fast page on `reached-a-team` stops |
| 01:02:40 | fast page on `desk-queue-short`, 20 seconds before its queue is empty |
| 01:03:00 | desk queue at 0 |
| 01:24:55 | slow page on `reached-a-team` stops |

**What the rehearsal changed in this runbook:** the deadline count. We had
written that an unassigned complaint "is not lost, only late"; the
rehearsal put a number on late (13 of 248 missed their legal deadline),
and the runbook now sends the incident to a post-mortem.
