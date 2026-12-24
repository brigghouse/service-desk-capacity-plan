# Service desk capacity plan

[![tests](https://github.com/brigghouse/service-desk-capacity-plan/actions/workflows/tests.yml/badge.svg)](https://github.com/brigghouse/service-desk-capacity-plan/actions/workflows/tests.yml)

How many people does an IT service desk need, when, and what does it cost? This project answers that
with 23,972 real incidents from a ServiceNow log (13 weeks, 2016).

## What I would tell the manager

1. **Staff to the shape of the day, not to the peak.** Monday at 09:00 needs 16 agents. Most hours need far fewer.
   A roster that follows demand needs about **19 FTE**; keeping 16 agents on all day needs about 37.
2. **Measure handling time before hiring.** It is the assumption that moves the answer most: 8 minutes per
   ticket means 14 FTE, 16 minutes means 24.
3. **Look at tickets that change team.** Tickets solved by the first team met the SLA 78% of the time.
   After five or more hand-overs it was 14%. If half of the tickets with two or more hand-overs did as well as those
   with one, the overall figure would go from 62.9% to 65.6%. That is a small gain, so routing alone will not fix the SLA.

![SLA by number of hand-overs](outputs/reassignments.png)

![Agents needed by hour](outputs/agents.png)

## The Excel model

[`outputs/capacity-plan.xlsx`](outputs/capacity-plan.xlsx) has live formulas. Change the yellow cells
(handling time, growth, salary, shrinkage) and the roster, headcount and yearly cost update.

## How it works

| Step | Where | What it does |
|---|---|---|
| Clean | [`sql/incident.sql`](sql/incident.sql) | 141,712 log events to one row per incident, with DuckDB |
| Forecast | [`sdplan/forecast.py`](sdplan/forecast.py) | Three simple models, tested on weeks they had not seen |
| Staff | [`sdplan/staffing.py`](sdplan/staffing.py) | Erlang C: fewest agents that answer 80% within 60 seconds |
| Cost | [`sdplan/staffing.py`](sdplan/staffing.py) | FTE and yearly cost |
| Export | [`sdplan/export.py`](sdplan/export.py) | Excel model and charts |

Forecast error (average over the last 7 weeks, each predicted only from earlier weeks):

| Model | Error per day | Error per hour |
|---|---|---|
| **Mean of all weeks (used)** | **23.4%** | **41.3%** |
| Weekly shape x median of last 4 weeks | 24.4% | 42.0% |
| Same as last week | 27.7% | 51.6% |

Two quiet weeks cause most of the error (49% and 61%). In the other five, the daily error was 8% to 14%. No model saw the
quiet weeks coming, so a real plan would need a holiday calendar.

## Run it

```bash
pip install -r requirements.txt
python -m sdplan.plan      # rebuilds every number, the workbook and the charts
python -m pytest           # 16 tests
```

The aggregates in `data/` are enough for that. To rebuild them, download the raw log from UCI and run
`python -m sdplan.build incident_event_log.csv`.

## Limits

- **Handling time, salary and shrinkage are my assumptions.** The log has no handling time. The costs are
  examples, not the real company's.
- Erlang C assumes every ticket is a call answered live and that nobody hangs up. That tends to ask for more people
  than a desk that also works from a queue.
- Hand-overs and missed SLAs go together, but the data does not show that one causes the other: harder tickets are
  also passed around more.
- The best model was chosen on the same seven weeks used to report its error, so its real error may be a little higher.
- It is one anonymised company in 2016. I kept the 13 full weeks and left out the rest of the file, which has only a few
  incidents per week.
- The plan covers Monday to Friday, 07:00 to 19:00, which is 86% of incidents.

## Data

Amaral, C., Fantinato, M. and Peres, S. (2018). *Incident management process enriched event log* [Dataset].
UCI Machine Learning Repository. <https://doi.org/10.24432/C57S4H>. Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The files in `data/` are aggregates I made from it.

Code: MIT licence. Ian Brighouse Quintana, 2026.
