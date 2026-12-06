"""Tableau üçün bütün dataları bir Excel faylına yığır: outputs/tableau_data.xlsx

Hər vərəq Tableau-da ayrıca cədvəl kimi görünür. Başlıq həmişə 1-ci sətirdədir,
formula yoxdur (Tableau Excel formulalarının nəticəsini oxumur), faizlər kəsr kimidir
(0.266 = 26.6%), sütun adları ASCII-dir ki, calculated field yazmaq asan olsun.

İşə salmaq:  python src/build_tableau_workbook.py
"""
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "outputs" / "tables"
OUT = ROOT / "outputs" / "tableau_data.xlsx"

LINE_AZ = {"Red": "Qırmızı", "Green": "Yaşıl", "Purple": "Bənövşəyi", "Network": "Şəbəkə"}
GROUP_TO_LINE = {
    "Şəbəkə (25 stansiya)": "Network",
    "Qırmızı xətt": "Red",
    "Yaşıl xətt": "Green",
    "Bənövşəyi xətt": "Purple",
}
DOW_AZ = ["Bazar ertəsi", "Çərşənbə axşamı", "Çərşənbə", "Cümə axşamı", "Cümə", "Şənbə", "Bazar"]
DAY_TYPE_AZ = {"workday": "İş günü", "saturday": "Şənbə", "sunday": "Bazar", "holiday": "Bayram"}


def daily_station():
    df = pd.read_csv(ROOT / "outputs" / "tableau_ready.csv", parse_dates=["date"])
    df = df.rename(columns={"gediş": "trips"})
    df["line_az"] = df["line"].map(LINE_AZ)
    df["dow_name"] = df["dow"].map(lambda d: DOW_AZ[d])
    df["day_type_az"] = df["day_type"].map(DAY_TYPE_AZ)
    df["period"] = df["post_line_split"].map({0: "Ayrılmadan əvvəl", 1: "Ayrılmadan sonra"})
    return df[[
        "date", "year", "month", "dow", "dow_name", "day_type", "day_type_az", "holiday_group",
        "post_line_split", "period", "station_id", "station", "line", "line_az",
        "is_comparable", "trips",
    ]]


def with_line(df, group_col):
    df = df.rename(columns={group_col: "group_az"})
    df.insert(1, "line", df["group_az"].map(GROUP_TO_LINE))
    return df


def counterfactual_daily():
    df = pd.read_csv(TABLES / "counterfactual_daily.csv", parse_dates=["date"])
    df = with_line(df, "group")
    df["gap"] = df["actual"] - df["counterfactual"]
    return df[["date", "line", "group_az", "actual", "counterfactual", "gap"]]


def impact_summary():
    df = pd.read_csv(TABLES / "did_by_group.csv")
    df.columns = ["group_az", "phase", "pre_yoy", "post_yoy", "did_effect",
                  "ci_low", "ci_high", "weeks_pre", "weeks_post"]
    for c in ["pre_yoy", "post_yoy", "did_effect", "ci_low", "ci_high"]:
        df[c] = df[c] / 100
    return with_line(df, "group_az")


def lost_trips():
    df = pd.read_csv(TABLES / "counterfactual_loss.csv")
    df.columns = ["group_az", "lost_trips_mln", "ci_low_mln", "ci_high_mln", "pct_of_expected"]
    df["pct_of_expected"] = df["pct_of_expected"] / 100
    return with_line(df, "group_az")


def station_impact():
    df = pd.read_csv(TABLES / "did_by_station.csv")
    df = df.rename(columns={"ciA_lo": "ci_a_low", "ciA_hi": "ci_a_high",
                            "effect_A": "effect_a", "effect_B": "effect_b", "pre_yoy_pct": "pre_yoy"})
    for c in ["pre_yoy", "effect_a", "ci_a_low", "ci_a_high", "effect_b"]:
        df[c] = df[c] / 100
    df["line_az"] = df["line"].map(LINE_AZ)
    df["significant"] = df["significant"].astype(str).str.lower().eq("true").astype(int)
    return df[["station_id", "station", "line", "line_az", "pre_yoy",
               "effect_a", "ci_a_low", "ci_a_high", "effect_b", "significant"]]


def weekly_yoy():
    df = pd.read_csv(TABLES / "weekly_yoy_groups.csv", parse_dates=["week_start"])
    df = with_line(df, "group")
    df["yoy"] = df["yoy_pct"] / 100
    df = df.rename(columns={"week": "week_rel_split", "cur": "trips_current",
                            "prev": "trips_prev_year", "n": "n_days"})
    return df[["week_start", "line", "group_az", "week_rel_split", "trips_current",
               "trips_prev_year", "n_days", "yoy"]]


def anomalies():
    df = pd.read_csv(TABLES / "anomalies_network_daily.csv", parse_dates=["date"])
    df["pct_vs_expected"] = df["pct_vs_expected"] / 100
    df["is_anomaly"] = df["is_anomaly"].astype(str).str.lower().eq("true").astype(int)
    df = df.rename(columns={"kateqoriya": "category", "holiday": "holiday_group"})
    df["day_type_az"] = df["day_type"].map(DAY_TYPE_AZ)
    return df[["date", "actual", "expected", "pct_vs_expected", "robust_z", "is_anomaly",
               "category", "explanation", "day_type", "day_type_az", "holiday_group",
               "near_holiday", "days_to_holiday"]]


def station_typology():
    df = pd.read_csv(TABLES / "station_clusters.csv")
    df = df.rename(columns={"tip": "type"})
    df["line_az"] = df["line"].map(LINE_AZ)
    return df[["station_id", "station", "line", "line_az", "cluster", "type",
               "avg_daily", "weekend_ratio", "summer_ratio"]]


def events():
    df = pd.read_csv(ROOT / "data" / "reference" / "external_events.csv",
                     parse_dates=["start_date", "end_date"])
    return df.rename(columns={"effect_on_metric": "effect"})


def data_quality():
    df = pd.read_csv(TABLES / "dq_summary.csv")
    df.columns = ["check", "result", "status", "decision"]
    return df


SHEETS = [
    ("daily_station", daily_station,
     "Əsas fakt cədvəli: stansiya × gün (2025-01-01 – 2026-10-31). KPI, trend, stansiya müqayisəsi."),
    ("counterfactual_daily", counterfactual_daily,
     "15.08.2026-dan sonra faktiki və kontrfaktual (ayrılma olmasaydı) gündəlik gedişlər, xətt üzrə."),
    ("impact_summary", impact_summary,
     "DiD effekti xətt və faza üzrə, 95% CI ilə. KPI kartları üçün (phase = 'Bütün dövr')."),
    ("lost_trips", lost_trips,
     "İtirilmiş gedişlər (mln), 15.08–31.10.2026, CI ilə."),
    ("station_impact", station_impact,
     "Stansiya üzrə DiD effekti (A fazası CI ilə, B fazası). Bar chart + error bar."),
    ("weekly_yoy", weekly_yoy,
     "Həftəlik illik dəyişmə (eyni həftə günü ilə müqayisə), xətt üzrə; ayrılmadan əvvəl və sonra."),
    ("anomalies", anomalies,
     "Şəbəkə səviyyəsində gündəlik faktiki və gözlənilən, robust z, anomaliya bayrağı və izah."),
    ("station_typology", station_typology,
     "Stansiya klasterləri (KMeans): həcm, həftəsonu və yay nisbəti."),
    ("events", events,
     "Xarici hadisələr (mənbə linki ilə) — qrafiklərdə annotasiya üçün."),
    ("data_quality", data_quality,
     "Data keyfiyyəti yoxlamalarının xülasəsi."),
]

FRACTION_COLS = {"pre_yoy", "post_yoy", "did_effect", "ci_low", "ci_high", "pct_of_expected",
                 "effect_a", "ci_a_low", "ci_a_high", "effect_b", "yoy", "pct_vs_expected",
                 "weekend_ratio", "summer_ratio"}
INT_COLS = {"trips", "actual", "expected", "counterfactual", "gap", "trips_current",
            "trips_prev_year", "avg_daily"}
DATE_COLS = {"date", "week_start", "start_date", "end_date"}

FONT = Font(name="Arial", size=10)
HEAD_FONT = Font(name="Arial", size=10, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")


def style(path, frames):
    wb = load_workbook(path)
    for name, df in frames.items():
        ws = wb[name]
        for row in ws.iter_rows():
            for cell in row:
                cell.font = FONT
        for j, col in enumerate(df.columns, start=1):
            letter = get_column_letter(j)
            head = ws.cell(row=1, column=j)
            head.font, head.fill = HEAD_FONT, HEAD_FILL
            fmt = None
            if col in DATE_COLS:
                fmt = "yyyy-mm-dd"
            elif col in FRACTION_COLS:
                fmt = "0.0%"
            elif col in INT_COLS:
                fmt = "#,##0"
            elif col.endswith("_mln"):
                fmt = "0.00"
            if fmt:
                for (cell,) in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                    cell.number_format = fmt
            sample = [len(str(col))] + [len(str(v)) for v in df[col].head(200)]
            ws.column_dimensions[letter].width = min(max(sample) + 2, 60)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    readme = wb.create_sheet("README", 0)
    readme.append(["sheet", "rows", "description", "join_keys"])
    keys = {"daily_station": "date, station_id, line", "counterfactual_daily": "date, line",
            "impact_summary": "line", "lost_trips": "line", "station_impact": "station_id, line",
            "weekly_yoy": "week_start, line", "anomalies": "date", "station_typology": "station_id, line",
            "events": "start_date", "data_quality": "—"}
    for name, _, desc in SHEETS:
        readme.append([name, len(frames[name]), desc, keys[name]])
    readme.append([])
    readme.append(["Qeyd", "", "Faizlər kəsr kimidir (−0.266 = −26.6%). line: Network / Red / Green / Purple. "
                   "Müqayisələrdə daily_station.is_comparable = 1 filtri (Avtovağzal və Xocəsən 23.09.2026-dan "
                   "pulsuz girişdir, datada yoxdur). dow: 0 = Bazar ertəsi … 6 = Bazar.", ""])
    readme.append(["Mənbə", "", "Bakı Metropoliteni (opendata.az); hesablamalar: src/analysis.py, "
                   "fayl: src/build_tableau_workbook.py", ""])
    for row in readme.iter_rows():
        for cell in row:
            cell.font = FONT
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    for cell in readme[1]:
        cell.font, cell.fill = HEAD_FONT, HEAD_FILL
    for letter, w in zip("ABCD", [22, 8, 90, 26]):
        readme.column_dimensions[letter].width = w
    readme.freeze_panes = "A2"
    wb.save(path)


def main():
    frames = {name: fn() for name, fn, _ in SHEETS}
    with pd.ExcelWriter(OUT, engine="openpyxl", datetime_format="yyyy-mm-dd") as xw:
        for name, df in frames.items():
            df.to_excel(xw, sheet_name=name, index=False)
    style(OUT, frames)
    for name, df in frames.items():
        print(f"{name:22s} {len(df):6d} rows  {list(df.columns)}")
    print("->", OUT)


if __name__ == "__main__":
    main()
