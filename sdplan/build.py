"""Turn the raw ServiceNow event log into one row per incident, then into the
small aggregates that are committed in data/. Run once: python -m sdplan.build RAW.csv"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# Outside these 13 full weeks the extract holds a handful of incidents a week,
# which is an artefact of how it was cut, not real demand.
START, END = "2016-02-29", "2016-05-30"


def connect(raw):
    con = duckdb.connect()
    con.execute("CREATE TABLE log AS SELECT * FROM read_csv(?, all_varchar=true, nullstr='?')", [str(raw)])
    con.execute((ROOT / "sql" / "incident.sql").read_text(), {"start": START, "end": END})
    return con


def main(raw):
    con = connect(raw)
    DATA.mkdir(exist_ok=True)
    for name in ("arrivals", "by_reassignment", "by_priority", "by_group", "summary"):
        q = (ROOT / "sql" / f"{name}.sql").read_text()
        con.execute(q).df().to_csv(DATA / f"{name}.csv", index=False)
        print(name, "ok")


if __name__ == "__main__":
    main(sys.argv[1])
