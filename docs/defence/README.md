# The defence

**The slides:** [`norvane-defence.pdf`](norvane-defence.pdf), nine pages,
for ten minutes. No live lab: everything shown is a screenshot or a figure
from a document of this repository, and each slide's foot says which.

| Slide | What it shows | Where it comes from |
|---|---|---|
| 1 | Norvane's two systems, and the incident that taught us most | [post-mortem](../postmortems/2026-12-22-provider-overload.md) |
| 2 | Our objectives, what pages, and the burn rate during the incident | [`slos.md`](../slos.md), [ADR 0001](../adr/0001-slo-objectives.md), [runbooks](../runbooks/README.md) |
| 3 | One trace, read aloud: a complaint that spent 19 business days in no queue | post-mortem; [ADR 0002](../adr/0002-telemetry.md) for what keeping it costs |
| 4 | The post-mortem's timeline, and what we changed the same night | post-mortem; [`dashboard.md`](../dashboard.md) |
| 5 | What each degradation level loses, measured | [`degradation.md`](../degradation.md) |
| 6 | The credit model's card | [model card](../governance/model-card.md), [data sheet](../governance/datasheet.md) |
| 7 | The classification, and our decision on age and sex, with its cost | [classification](../governance/classification.md), [gap analysis](../governance/gap-analysis.md), [ADR 0003](../adr/0003-sensitive-attributes.md) |
| 8 | Who answers for what, and the model we decided to retire | [`operating-model/`](../operating-model/), [ADR 0004](../adr/0004-scorecard.md) |
| 9 | What we would do next, and why first | post-mortem's actions; [maturity](../operating-model/maturity.md) |

## The screenshots

All four were taken on 2026-12-22 on the lab of the incident (commit
`3696578`, started 2026-12-21 at 23:52:19 UTC), from Grafana.

| File | Slide | What | Time range shown |
|---|---|---|---|
| [`img/burn.png`](img/burn.png) | 2 | dashboard *Complaint platform: SLOs*, panel *Burn rate* of `triaged-in-time` | 01:00 to 01:50 UTC |
| [`img/trace.png`](img/trace.png) | 3 | Explore on Tempo, trace `efc738110d12a30fb74ec8147f5f6c72` | the trace starts at 01:09:26 UTC. Explore shows the laptop's time, UTC+1: 02:09:26 on the picture |
| [`img/desk.png`](img/desk.png) | 4 | dashboard *Complaint platform: observability*, panel *Triage queue and dispatch desk queue* | 01:00 to 02:45 UTC |
| [`img/missed.png`](img/missed.png) | 4 | the same dashboard, panel *Deadlines missed, per minute* | 01:00 to 02:45 UTC |

## Rebuilding the PDF

[`slides.html`](slides.html) is the source: one `<section>` per slide,
1280 by 720 pixels. Any Chromium browser prints it, one slide a page:

    msedge --headless=new --no-pdf-header-footer --print-to-pdf=norvane-defence.pdf slides.html
