import json
import math
from pathlib import Path

import numpy as np
import pytest

from sdplan.build import connect
from sdplan.forecast import MODELS, WEEK, backtest, load_hourly, wape
from sdplan.plan import compute
from sdplan.staffing import agents_needed, annual_cost, erlang_c, service_level

ROOT = Path(__file__).resolve().parent.parent


def test_erlang_c_one_agent_equals_load():
    # M/M/1: the chance of waiting is the utilisation
    assert erlang_c(1, 0.6) == pytest.approx(0.6)


def test_erlang_c_two_agents_matches_closed_form():
    a = 1.2
    top = a**2 / 2 * 2 / (2 - a)
    assert erlang_c(2, a) == pytest.approx(top / (1 + a + top))


def test_unstable_queue_has_no_service():
    assert erlang_c(3, 3) == 1.0
    assert service_level(3, 15, 12, 60) == 0.0


@pytest.mark.parametrize("rate", [0.5, 5, 22, 56])
def test_agents_needed_is_the_minimum(rate):
    n = agents_needed(rate)
    assert service_level(n, rate, 12, 60) >= 0.80
    assert n == 1 or service_level(n - 1, rate, 12, 60) < 0.80


def test_no_demand_needs_nobody():
    assert agents_needed(0) == 0


def test_cost_by_hand():
    fte, cost = annual_cost(262.5, shrinkage=0.30, hours_week=37.5, salary=20000, on_cost=0.10)
    assert fte == pytest.approx(10)
    assert cost == pytest.approx(220000)


def test_every_model_is_exact_on_a_repeating_week():
    week = np.arange(WEEK) % 24 + 1.0
    for f in MODELS.values():
        assert np.allclose(f(np.tile(week, 6)), week)


def test_backtest_never_sees_the_future():
    a = np.tile(np.arange(WEEK) + 1.0, 8)
    b = a.copy()
    b[-WEEK:] *= 50
    fa, fb = backtest(a, first=6), backtest(b, first=6)
    assert (fa.forecast == fb.forecast).all()


def test_wape():
    assert wape([10, 10], [8, 13]) == pytest.approx(0.25)


def test_hourly_series_is_whole_weeks():
    s = load_hourly(ROOT / "data" / "arrivals.csv")
    assert len(s) == 13 * WEEK and s.index[0].dayofweek == 0


def test_sql_keeps_last_event_per_incident(tmp_path):
    f = tmp_path / "log.csv"
    head = "number,opened_at,resolved_at,sys_updated_at,sys_mod_count,made_sla,reassignment_count,reopen_count,priority,assignment_group\n"
    f.write_text(head
                 + "INC1,1/3/2016 09:00,?,1/3/2016 09:05,2,true,0,0,3 - Moderate,Group 1\n"
                 + "INC1,1/3/2016 09:00,1/3/2016 11:30,1/3/2016 11:30,10,false,3,0,3 - Moderate,Group 2\n"
                 + "INC2,1/9/2016 09:00,?,1/9/2016 09:05,0,true,0,0,3 - Moderate,Group 1\n")
    rows = connect(f).execute("SELECT number, hours, made_sla, reassignments FROM incident").fetchall()
    assert rows == [("INC1", 2.5, False, 3)]


def test_published_results_match_the_code():
    out, *_ = compute()
    saved = json.loads((ROOT / "outputs" / "results.json").read_text())
    assert json.loads(json.dumps(out)) == saved


def test_workbook_formulas_agree_with_python(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from sdplan.export import workbook
    out, _, week, need = compute()
    workbook(tmp_path / "p.xlsx", week, need)
    wb = openpyxl.load_workbook(tmp_path / "p.xlsx")
    total = 0
    for row in wb["Demand"].iter_rows(min_row=2, min_col=2):
        for c in row:
            base = c.value * 12 / 60
            minimum = wb["Erlang minimum"][c.coordinate].value
            total += math.ceil(c.value * 12 / 60 + (minimum - base) - 1e-6)     # the Roster formula, base case
    assert total == out["agent_hours_per_week"]
