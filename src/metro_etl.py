"""
Bakı Metrosu layihəsi - ETL (Extract / Transform / Load)

Xam faylları (2025, 2026 sərnişin datası + istehsalat təqvimi) oxuyur, təmizləyir,
stansiya master datasını (golden record) tətbiq edir və SQLite bazasına yükləyir.

İstifadə:  python src/metro_etl.py
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REF = ROOT / "data" / "reference"
PROC = ROOT / "data" / "processed"
SQL = ROOT / "sql"
DB_PATH = PROC / "metro.db"

# 15 avqust 2026: "28 May" - "Nizami" arasında qatar hərəkəti dayandırıldı
# (Qırmızı və Yaşıl xətlərin ayrılması layihəsi).
SPLIT_DATE = pd.Timestamp("2026-08-15")

# --------------------------------------------------------------------------
# 1. Stansiya master datası (golden record)
#    canonical ad = 2025 faylındakı yazılış; 2026 faylı transliterasiya edilmiş adlardan istifadə edir
# --------------------------------------------------------------------------
# (station_id, canonical_name, name_2026_variant, display_name, line, opened_year)
STATIONS = [
    ("S01", "İçərişəhər",         "Icherisheher",       "İçərişəhər",         "Red",    1967),
    ("S02", "Sahil",              "Sahil",              "Sahil",              "Red",    1967),
    ("S03", "28 May",             "28-May",             "28 May",             "Red",    1967),
    ("S04", "Gənclik",            "Ganjlik",            "Gənclik",            "Red",    1967),
    ("S05", "Nəriman Nərimanov",  "Nariman Narimanov",  "Nəriman Nərimanov",  "Red",    1967),
    ("S06", "Bakmil",             "Bakmil",             "Bakmil",             "Red",    1979),
    ("S07", "Ulduz",              "Ulduz",              "Ulduz",              "Red",    1970),
    ("S08", "Koroglu",            "Koroghlu",           "Koroğlu",            "Red",    1972),
    ("S09", "Qara Qarayev",       "Gara Garayev",       "Qara Qarayev",       "Red",    1972),
    ("S10", "Neftçilər",          "Neftchilar",         "Neftçilər",          "Red",    1972),
    ("S11", "Xalqlar Dostluğu",   "Khalglar Dostlughu", "Xalqlar Dostluğu",   "Red",    1989),
    ("S12", "Əhmədli",            "Akhmedli",           "Əhmədli",            "Red",    1989),
    ("S13", "Həzi Aslanov",       "Hazi Aslanov",       "Həzi Aslanov",       "Red",    2002),
    ("S14", "Dərnəgül",           "Darnagul",           "Dərnəgül",           "Green",  2011),
    ("S15", "Azadlıq prospekti",  "Azadlig Prospekti",  "Azadlıq prospekti",  "Green",  2009),
    ("S16", "Nəsimi",             "Nasimi",             "Nəsimi",             "Green",  2008),
    ("S17", "Memar Əcəmi",        "Memar Ajami",        "Memar Əcəmi",        "Green",  1985),
    ("S18", "20 Yanvar",          "20 Yanvar",          "20 Yanvar",          "Green",  1985),
    ("S19", "İnşaatçılar",        "Inshaatchilar",      "İnşaatçılar",        "Green",  1985),
    ("S20", "Elmlər Akademiyası", "Elmlar Akademiyasi", "Elmlər Akademiyası", "Green",  1985),
    ("S21", "Nizami",             "Nizami",             "Nizami",             "Green",  1976),
    ("S22", "Cəfər Cabbarlı",     "Jafar Jabbarli",     "Cəfər Cabbarlı",     "Green",  1993),
    ("S23", "Xətai",              "Khatai",             "Xətai",              "Green",  1968),
    ("S24", "Memar Əcəmi-2",      "Memar Ajami 2",      "Memar Əcəmi-2",      "Purple", 2016),
    ("S25", "8 Noyabr",           "8 Noyabr",           "8 Noyabr",           "Purple", 2021),
    ("S26", "Avtovağzal",         "Avtovaghzal",        "Avtovağzal",         "Purple", 2016),
    ("S27", "Xocəsən",            "Khocasen",           "Xocəsən",            "Purple", 2022),
]
# 2026-09-23 tarixindən giriş pulsuz olan iki stansiya (Xocəsən, Avtovağzal): datasetdə gedişlər kart/NFC doğrulaması
# ilə sayıldığı üçün qeydlər kəsilir. Zaman müqayisələrində "müqayisə edilə bilən şəbəkə" (comparable network) bunları xaric edir.
GAP_STATIONS = {"S26", "S27"}


def station_master() -> pd.DataFrame:
    df = pd.DataFrame(
        STATIONS,
        columns=["station_id", "name_canonical", "name_2026_variant", "name_display", "line", "opened_year"],
    )
    df["is_comparable"] = (~df.station_id.isin(GAP_STATIONS)).astype(int)
    df["line_source"] = "analyst-assigned (counts match Wikipedia: Red 13 / Green 10 / Purple 4); verify with data owner"
    df["comparability_note"] = np.where(
        df.is_comparable == 1,
        "",
        "2026-09-23-dən giriş müvəqqəti pulsuz (Bakı Metropoliteni + AYNA); kart/NFC doğrulaması yoxdur -> gediş qeydə alınmır. "
        "Müqayisə edilə bilən şəbəkədən xaric edilib.",
    )
    return df


# --------------------------------------------------------------------------
# 2. Sərnişin faylları
# --------------------------------------------------------------------------
def _read_2025() -> pd.DataFrame:
    # ayırıcı ';', UTF-8, CRLF
    df = pd.read_csv(RAW / "passenger_2025.csv", sep=";", encoding="utf-8")
    df.columns = ["raw_date", "station_raw", "trips"]
    df["source_file"] = "passenger_2025.csv"
    return df


def _read_2026() -> pd.DataFrame:
    # ayırıcı ',', UTF-8 BOM, 4 boş əlavə sütun (başlıqda yoxdur, sətirlərdə ',,,,' var)
    df = pd.read_csv(RAW / "passenger_2026.csv", encoding="utf-8-sig")
    df = df.iloc[:, :3].copy()
    df.columns = ["raw_date", "station_raw", "trips"]
    df["source_file"] = "passenger_2026.csv"
    return df


def load_fact() -> tuple[pd.DataFrame, dict]:
    """Xam sərnişin faylları -> standartlaşdırılmış fakt cədvəli + təmizləmə statistikası."""
    raw = pd.concat([_read_2025(), _read_2026()], ignore_index=True)
    stats = {"rows_raw": len(raw)}

    # tarix: başlıq "gün.ay.il" deyir, amma dəyərlər ISO "YYYY-MM-DD 00:00:00,000" formatındadır
    raw["date"] = pd.to_datetime(raw["raw_date"].str[:10], format="%Y-%m-%d", errors="raise")

    # stansiya adlarının unifikasiyası (golden record)
    sm = station_master()
    name_map = {}
    for _, r in sm.iterrows():
        name_map[r["name_canonical"]] = r["station_id"]
        name_map[r["name_2026_variant"]] = r["station_id"]
    raw["station_id"] = raw["station_raw"].map(name_map)
    unmapped = raw[raw.station_id.isna()].station_raw.unique()
    if len(unmapped):
        raise ValueError(f"Master datada olmayan stansiya adları: {unmapped}")
    stats["distinct_raw_station_names"] = raw.station_raw.nunique()
    stats["distinct_station_ids"] = raw.station_id.nunique()

    dup = raw.duplicated(["date", "station_id"], keep=False)
    stats["duplicate_station_days"] = int(dup.sum())
    raw = raw.drop_duplicates(["date", "station_id"], keep="first")

    stats["non_positive_values"] = int((raw.trips <= 0).sum())
    fact = raw[["date", "station_id", "trips", "station_raw", "source_file"]].sort_values(["date", "station_id"])
    return fact.reset_index(drop=True), stats


# --------------------------------------------------------------------------
# 3. İstehsalat təqvimi (qeyri-iş günləri)
# --------------------------------------------------------------------------
_GROUPS = [  # (açar söz, qrup)
    ("Yeni il", "Yeni il"), ("hüzn", "Ümumxalq hüzn günü (20 Yan)"), ("qadınlar", "Qadınlar günü"),
    ("Novruz", "Novruz"), ("Qələbə", "Qələbə günü (9 May)"), ("Müstəqillik", "Müstəqillik günü"),
    ("qurtuluş", "Milli Qurtuluş günü"), ("Silahlı", "Silahlı Qüvvələr günü"), ("Ramazan", "Ramazan"),
    ("Qurban", "Qurban"), ("Zəfər", "Zəfər günü"), ("Bayraq", "Dövlət Bayrağı günü"),
    ("həmrəyliyi", "Həmrəylik günü (31 Dek)"), ("seçki", "Seçki günü"),
]


def _group_of(name: str) -> str:
    for key, grp in _GROUPS:
        if key.lower() in name.lower():
            return grp
    return "Digər"


def load_calendar() -> tuple[pd.DataFrame, dict]:
    cal = pd.read_csv(RAW / "istehsalat_tqvimi_2015_2026.csv", encoding="utf-8-sig")
    cal.columns = ["holiday_name", "raw_date"]
    stats = {"calendar_rows_raw": len(cal)}
    cal = cal.dropna(subset=["raw_date"]).copy()
    cal["date"] = pd.to_datetime(cal["raw_date"], format="%m/%d/%Y")  # başlıq: ay/gün/il
    stats["calendar_duplicate_dates"] = int(cal.duplicated("date").sum())
    cal["is_shifted"] = cal.holiday_name.str.contains("Dəyişdirilmiş", case=False)
    cal["holiday_group"] = cal.holiday_name.map(_group_of)
    agg = (
        cal.groupby("date")
        .agg(
            holiday_name=("holiday_name", lambda s: " + ".join(dict.fromkeys(s))),
            holiday_group=("holiday_group", lambda s: " + ".join(dict.fromkeys(s))),
            is_shifted_day_off=("is_shifted", "all"),
        )
        .reset_index()
    )
    stats["calendar_unique_dates"] = len(agg)
    return agg, stats


def build_dim_date(start: str, end: str, cal: pd.DataFrame) -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(start, end)})
    d["year"] = d.date.dt.year
    d["month"] = d.date.dt.month
    d["iso_week"] = d.date.dt.isocalendar().week.astype(int)
    d["dow"] = d.date.dt.dayofweek  # 0=Bazar ertəsi
    d["is_weekend"] = (d.dow >= 5).astype(int)
    d = d.merge(cal, on="date", how="left")
    d["is_holiday"] = d.holiday_name.notna().astype(int)
    d["is_shifted_day_off"] = d.is_shifted_day_off.fillna(False).astype(int)
    d["day_type"] = np.select(
        [d.is_holiday == 1, d.dow == 5, d.dow == 6], ["holiday", "saturday", "sunday"], default="workday"
    )
    hol = set(d.loc[d.is_holiday == 1, "date"])
    near = {x + pd.Timedelta(days=k) for x in hol for k in (-1, 1)} - hol
    d["near_holiday"] = d.date.isin(near).astype(int)
    d["post_line_split"] = (d.date >= SPLIT_DATE).astype(int)
    d["date"] = d["date"].dt.strftime("%Y-%m-%d")
    return d


# --------------------------------------------------------------------------
# 4. SQLite-a yükləmə və SQL skriptlərinin icrası
# --------------------------------------------------------------------------
OFFICIAL_TOTALS = pd.DataFrame(
    [
        ("2025-01-01", "2025-12-31", 226_803_100, "Dövlət Statistika Komitəsi (abc.az, 19.01.2026)",
         "https://abc.az/en/news/194234/last-year-the-number-of-passengers-on-baku-metro-decreased"),
        ("2025-01-01", "2025-09-30", 162_575_800, "Dövlət Statistika Komitəsi (abc.az, 02.12.2025)",
         "https://abc.az/en/news/190384/the-metro-earned-nearly-79-million-manats-on-carriages-for-9-months"),
    ],
    columns=["period_start", "period_end", "official_passengers", "source", "url"],
)


def build_database(verbose: bool = True) -> dict:
    PROC.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)

    fact, fstats = load_fact()
    cal, cstats = load_calendar()
    sm = station_master()
    dim_date = build_dim_date(fact.date.min().strftime("%Y-%m-%d"), fact.date.max().strftime("%Y-%m-%d"), cal)

    fact_out = fact.copy()
    fact_out["date"] = fact_out["date"].dt.strftime("%Y-%m-%d")

    # fayllara yaz (GitHub-da baxmaq və Tableau üçün)
    sm.to_csv(REF / "station_master.csv", index=False, encoding="utf-8")
    cal.assign(date=cal.date.dt.strftime("%Y-%m-%d")).to_csv(REF / "holiday_calendar_clean.csv", index=False, encoding="utf-8")
    fact_out.to_csv(PROC / "fact_daily_trips.csv", index=False, encoding="utf-8")
    dim_date.to_csv(PROC / "dim_date.csv", index=False, encoding="utf-8")

    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    sm.to_sql("dim_station", con, index=False)
    dim_date.to_sql("dim_date", con, index=False)
    fact_out.to_sql("fact_trips", con, index=False)
    OFFICIAL_TOTALS.to_sql("ref_official_totals", con, index=False)
    for script in ("01_indexes_views.sql",):
        con.executescript((SQL / script).read_text(encoding="utf-8"))
    con.commit()
    con.close()

    stats = {**fstats, **cstats, "rows_clean": len(fact_out)}
    if verbose:
        for k, v in stats.items():
            print(f"{k:32s} {v}")
    return stats


if __name__ == "__main__":
    build_database()
