# On-call charter

The page we would hand to whoever is on call for the complaint platform
next week. It says what the rota covers, what wakes whom, when to call
someone else, and when an incident gets a post-mortem.

## Scope and hours

**Covered:** the complaint platform, end to end: the gateway, the triage
queue and service, the drafter, the nightly regulatory report, the link to
the LLM provider, and the dispatch desk's queue as a signal (the desk's
staffing is the desk lead's, not ours).

**Not covered:** the routing table (owned by the complaints operations
team), the content of replies, and the credit platform, which has its own
rota.

**Hours:** pages are answered **24 hours a day, 7 days a week**. Complaints
arrive at any hour, the LLM provider fails at any hour, and the 15
business days the law gives start when the complaint arrives, not when we
wake up. **Tickets are read on the next business day**, by 10:00.

## The rota

| Role | Who | Shift |
|---|---|---|
| **Primary** | a platform engineer | one week, Monday 10:00 to Monday 10:00 |
| **Secondary** | another platform engineer, primary the week after | the same week |
| **Model contact** | the complaints model owner | business hours; called by the primary, never paged directly at night |
| **Business contact** | the complaints product owner | reachable by phone at any hour for the three decisions that are theirs (below) |

**Handover**, every Monday at 10:00, in writing, fifteen minutes:

1. incidents of the week and their state;
2. the degradation level the platform is at, and why, if it is not 1;
3. error budget spent per objective over 30 days, from the dashboard
   *Complaint platform: SLOs*;
4. open tickets, and any release planned for the coming week;
5. runbooks changed or rehearsed.

Nobody is primary two weeks in a row, and a primary who was woken twice in
one night hands the next night to the secondary.

**In this project** one person holds every role
([`operating-model/team.md`](operating-model/team.md)); the charter is
written for the team Norvane would have.

## What pages whom, and what opens a ticket

`python slo/build.py` gives every objective three alerts, from
`slo/slos.py`:

| Alert | Fires when | Severity |
|---|---|---|
| `SLOBurn14_4x` | the budget burns at 14.4 times the sustainable rate over 1 hour **and** over 5 minutes (2% of the 30-day budget in an hour) | **page** |
| `SLOBurn6x` | 6 times over 6 hours **and** over 30 minutes (5% of the budget in six hours) | **page** |
| `SLOBurn1x` | the sustainable rate over 3 days **and** over 6 hours (10% of the budget in three days) | **ticket** |

That is 25 alerts for nine objectives: `answered-in-time` has the ticket
only (`"pages": False` in `slo/slos.py`).

| Objective (label `slo`) | Pages | Who receives it | First action |
|---|---|---|---|
| `triaged-in-time` (99.9%) | fast and slow | primary | are LLM calls failing? [`runbooks/llm-unreachable.md`](runbooks/llm-unreachable.md) |
| `valid-triage` (99%) | fast and slow | primary | what was released: a prompt, or a new model version at the provider? If a prompt: roll it back |
| `reached-a-team` (99.9%) | fast and slow | primary; model contact told at once in business hours | [`runbooks/triage-v2.md`](runbooks/triage-v2.md) |
| `answered-in-time` (98%) | **never** | ticket to the complaints product owner | read with compliance on the next business day: which deadlines, which cause; a post-mortem is due if the platform caused any (below) |
| `routed-right` (98%) | fast and slow | primary, who hands it to the model contact | was anything released in the last two days? If yes, roll back; if no, this is the model contact's: the teams are sending complaints back |
| `gateway-available` (99.9%) | fast and slow | primary | `docker compose ps`, then the gateway's logs: complaints are being refused at the door |
| `drafts-fast` (99%) | fast and slow | primary | [`runbooks/llm-slow.md`](runbooks/llm-slow.md) |
| `report-on-time` (95%) | fast and slow | primary | rerun the nightly report; if it fails twice, call the secondary: the report has a regulatory deadline |
| `desk-queue-short` (99%) | fast and slow | primary, **and the dispatch desk lead** | is `reached-a-team` also burning? Then it is the same incident (below). If not: the desk is short of people, which is the desk lead's to fix |
| every objective | ticket (`SLOBurn1x`) | the owner named above; `routed-right` and `valid-triage` to the model contact | next business day; a ticket that fires three days running is raised at the handover |

**Three decisions the primary does not take alone**, because they are the
business's:

1. staying at **level 4** (everything to the desk): the primary switches
   and calls the complaints product owner, who decides whether to stay,
   for one hour at most ([`degradation.md`](degradation.md));
2. anything said to customers, or to the regulator;
3. going back to a release that was rolled back.

Everything else in the runbooks, rollbacks and degradation levels 2 and 3
included, the primary decides and does without asking
([`operating-model/change-workflow.md`](operating-model/change-workflow.md),
emergency lane).

## Escalation

| When | Who is called |
|---|---|
| a page is not acknowledged within **5 minutes** | the secondary, automatically |
| the cause is not found within **15 minutes**, or the runbook's rollback did not stop the burn | the secondary, by the primary; two people from then on |
| the platform has been at level 3 for **30 minutes**, or has just gone to level 4 | the complaints product owner |
| a legal deadline has been, or is about to be, missed because of the platform | the complaints product owner and the AI risk and governance lead, the same day |
| the LLM provider is failing for more than 15 minutes | the provider's support, by the secondary, with our request ids; the status page is checked first |
| an incident lasts more than **2 hours**, or level 4 more than 1 hour | the head of the platform team, who informs the management body if it is major |

The primary stays the **incident owner** until they say, in writing, who
takes over.

## One cause, several pages

One failure moves several objectives. The first page **opens the
incident**; every alert that starts in the next 30 minutes is **attached to
it** unless the primary shows it is unrelated. One incident has one owner
and one timeline, whatever the number of alerts.

The chains we expect, from reading the code (`lab/triage.py`,
`lab/drafter.py`) and from incident I1 in
[`operating-model/change-workflow.md`](operating-model/change-workflow.md).
Each one is checked when its runbook is rehearsed
([`runbooks/`](runbooks/README.md)), and this table is corrected then:

| Cause | First alert | Then |
|---|---|---|
| a triage prompt release that the routing table does not know | `reached-a-team` | `desk-queue-short`, as unassigned complaints pile up at the desk; days later `answered-in-time`, as a ticket |
| the LLM provider refusing or unreachable | `triaged-in-time` | no second page expected: the drafter falls back to its templates by itself. `answered-in-time` later, as a ticket, for the complaints left at `triage_failed` |
| the LLM provider slow | `drafts-fast` | `triaged-in-time` if it lasts |

Two rules follow:

- **A downstream alert does not page a second person.** While
  `reached-a-team` is paging, `desk-queue-short` is attached to the same
  incident and the desk lead is *told*, by the incident owner.
- **`answered-in-time` never pages**, by construction: a deadline is missed
  15 business days after the complaint arrived, long after the cause paged.
  A page then would wake someone about a cause already handled.

The lab has no Alertmanager, so the grouping is a rule for people here. With
one, it would be `group_by: [incident]` and an inhibition of
`desk-queue-short` while `reached-a-team` fires.

## When a post-mortem is due

Agreed before any incident, so that nobody has to argue for one afterwards:

1. **one incident spent more than 20% of one objective's 30-day error
   budget;**
2. **any legal deadline was missed because of the platform, whatever share
   of the budget it spent.** One customer answered late because of us is
   enough;
3. the platform ran at **level 4** outside a planned drill, for any
   length of time;
4. an **emergency change** was made and not reversed within the hour;
5. anyone on the rota asks for one.

The post-mortem is **blameless**, written by the incident owner within
**five business days**, kept in [`postmortems/`](postmortems/), and read at
the next handover. Each action in it has a role and a date; the actions are
followed at the handover until they are closed.
