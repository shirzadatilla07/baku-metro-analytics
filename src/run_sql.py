"""SQL skriptlərini icra edir; "-- name:" ilə işarələnmiş sorğuların nəticələrini outputs/tables/*.csv-yə yazır."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "metro.db"
OUT = ROOT / "outputs" / "tables"


def split_named_queries(sql_text: str) -> dict[str, str]:
    parts = re.split(r"^-- name:\s*(\w+)\s*$", sql_text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run_all(verbose=True) -> dict[str, pd.DataFrame]:
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "02_kpis.sql").read_text(encoding="utf-8"))
    results = {}
    for script in ("03_data_quality.sql", "04_adhoc_requests.sql"):
        for name, q in split_named_queries((ROOT / "sql" / script).read_text(encoding="utf-8")).items():
            df = pd.read_sql(q, con)
            df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
            results[name] = df
    for view in ("v_kpi_monthly", "v_station_monthly", "v_daytype_profile"):
        df = pd.read_sql(f"SELECT * FROM {view}", con)
        df.to_csv(OUT / f"{view}.csv", index=False, encoding="utf-8")
        results[view] = df
    con.commit()
    con.close()
    if verbose:
        for k, v in results.items():
            print(f"{k}: {len(v)} sətir")
    return results


if __name__ == "__main__":
    run_all()
