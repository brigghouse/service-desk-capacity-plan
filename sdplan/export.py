"""Excel model with live formulas, and two charts."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L

DAYS, OPEN, CLOSE = ["Mon", "Tue", "Wed", "Thu", "Fri"], 7, 19
INPUT = PatternFill("solid", fgColor="FFF2CC")
HEAD = PatternFill("solid", fgColor="1F3864")


def _head(ws, row, vals):
    for c, v in enumerate(vals, 1):
        x = ws.cell(row, c, v)
        x.font, x.fill, x.alignment = Font(bold=True, color="FFFFFF"), HEAD, Alignment(horizontal="center", wrap_text=True)


def workbook(path, week, need):
    wb = Workbook()
    wb.properties.creator = "Ian Brighouse Quintana"
    a = wb.active
    a.title = "Plan"
    a["A1"], a["A1"].font = "Service desk capacity plan", Font(bold=True, size=14)
    a["A2"] = "Change the yellow cells. Everything else is calculated."
    _head(a, 4, ["Assumption", "Value", "Where it comes from"])
    rows = [("Handling time per incident (minutes)", 12, "ASSUMPTION. Not in the data; measure it first."),
            ("Demand change vs forecast", 0, "Use 0.1 for 10% growth"),
            ("Agents above the Erlang C minimum, per hour", 0, "Extra cover"),
            ("Shrinkage (leave, training, breaks)", 0.30, "ASSUMPTION, common planning value"),
            ("Contract hours per week", 37.5, "ASSUMPTION"),
            ("Salary (GBP)", 27000, "ASSUMPTION, replace with your pay band"),
            ("Employer on-cost", 0.20, "ASSUMPTION")]
    for i, (n, v, s) in enumerate(rows, 5):
        a.cell(i, 1, n), a.cell(i, 2, v), a.cell(i, 3, s)
        a.cell(i, 2).fill = INPUT
    for r, f in ((6, "0%"), (8, "0%"), (10, "#,##0"), (11, "0%")):
        a.cell(r, 2).number_format = f
    _head(a, 14, ["Result", "Value", "How"])
    n = CLOSE - OPEN + 1
    rng = f"Roster!B2:F{n}"
    res = [("Incidents in staffed hours, per week", f"=SUM(Demand!B2:F{n})*(1+B6)", "Forecast x demand change", "#,##0"),
           ("Agent hours needed per week", f"=SUM({rng})", "Sum of the Roster sheet", "#,##0"),
           ("Headcount (FTE)", "=B16/(1-B8)/B9", "Agent hours / (1 - shrinkage) / contract hours", "0.0"),
           ("Yearly cost (GBP)", "=B17*B10*(1+B11)", "FTE x salary x (1 + on-cost)", "#,##0"),
           ("Cost per incident (GBP)", "=B18/(B15*52)", "Yearly cost / yearly incidents in staffed hours", "0.00"),
           ("Busiest hour, agents", f"=MAX({rng})", "Peak of the Roster sheet", "0")]
    for i, (k, f, h, nf) in enumerate(res, 15):
        a.cell(i, 1, k), a.cell(i, 2, f), a.cell(i, 3, h)
        a.cell(i, 2).number_format, a.cell(i, 2).font = nf, Font(bold=True)
    a["A22"] = ("Roster rule: the Python model finds the Erlang C minimum (80% answered in 60 seconds). The sheet keeps the same "
                "spare capacity per hour when you change demand or handling time, so treat large changes as an estimate and rerun the model.")
    a["A22"].alignment = Alignment(wrap_text=True, vertical="top")
    a.merge_cells("A22:C22")
    a.row_dimensions[22].height = 50
    for c, w in zip("ABC", (46, 14, 52)):
        a.column_dimensions[c].width = w

    d, r = wb.create_sheet("Demand"), wb.create_sheet("Roster")
    e = wb.create_sheet("Erlang minimum")
    for ws in (d, r, e):
        _head(ws, 1, ["Hour"] + DAYS)
        ws.freeze_panes = "B2"
        for i, h in enumerate(range(OPEN, CLOSE), 2):
            ws.cell(i, 1, f"{h:02d}:00")
        ws.conditional_formatting.add(f"B2:F{n}", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="5B9BD5"))
    for di in range(5):
        for i, h in enumerate(range(OPEN, CLOSE), 2):
            c = L(di + 2)
            d.cell(i, di + 2, round(float(week[di][h]), 2)).number_format = "0.0"
            e.cell(i, di + 2, need[di][h - OPEN])
            # spare agents at the base case, carried over to the new load
            base = f"Demand!{c}{i}*12/60"
            r.cell(i, di + 2, f"=ROUNDUP(Demand!{c}{i}*(1+Plan!$B$6)*Plan!$B$5/60+('Erlang minimum'!{c}{i}-{base})-0.000001,0)+Plan!$B$7")
    wb.save(path)


def charts(out, week, need):
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    r = pd.read_csv(out.parent / "data" / "by_reassignment.csv", dtype={"reassignments": str})
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    b = ax.bar(r.reassignments, r.sla_met * 100, color=["#1F3864"] + ["#8FAADC"] * 4)
    ax.bar_label(b, [f"{v * 100:.0f}%\n{n:,} tickets" for v, n in zip(r.sla_met, r.incidents)], padding=3, fontsize=9)
    ax.set(ylim=(0, 100), ylabel="Tickets that met the SLA (%)", xlabel="Times the ticket changed team")
    ax.set_title("Tickets that change team meet the SLA less often", loc="left", fontweight="bold")
    fig.tight_layout(), fig.savefig(out / "reassignments.png", dpi=150), plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    h = list(range(OPEN, CLOSE))
    ax.step(h, need[0], where="mid", color="#1F3864", lw=2.2)
    ax.step(h, need[4], where="mid", color="#8FAADC", lw=2.2)
    ax.text(9.7, need[0][2] + .6, "Monday", color="#1F3864", va="center")
    ax.text(8.6, need[4][2] - .8, "Friday", color="#5B7DB8", va="center")
    ax.set(xticks=h, yticks=range(0, 17, 4), ylim=(0, None), xlim=(6.5, 18.5), xlabel="Hour of day", ylabel="Agents needed")
    ax.set_title("Agents needed by hour (80% answered in 60 s, 12 min each)", loc="left", fontweight="bold")
    fig.tight_layout(), fig.savefig(out / "agents.png", dpi=150), plt.close(fig)
