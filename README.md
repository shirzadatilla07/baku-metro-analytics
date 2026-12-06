# Bakı Metrosu: sərnişin axınının analizi, KPI monitorinqi və xətlərin ayrılmasının təsiri

Data analitik portfolio layihəsi (SQL · Python · statistika · KPI · anomaliya və kök səbəb · təsir qiymətləndirməsi · interaktiv dashboard · data governance).

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![SQLite](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white) ![Tableau](https://img.shields.io/badge/Tableau-2026.3-E97627?logo=tableau&logoColor=white) ![Jupyter](https://img.shields.io/badge/Notebook-Jupyter-F37626?logo=jupyter&logoColor=white)

**İnteraktiv dashboard:** [Tableau Public-də açın](https://public.tableau.com/app/profile/atilla.shirzad/viz/Dashboard_17965685991430/bkKPIicmal)

**Sual.** 15 avqust 2026-da Qırmızı və Yaşıl xətlər ayrıldı ("28 May" – "Nizami" arası qatar hərəkəti dayandırıldı). Sərnişin axını nə qədər, harada və hansı dinamika ilə dəyişdi?

## Əsas nəticələr
| | |
|---|---|
| Şəbəkə (25 stansiya), mövsüm düzəlişi ilə təsir (DiD) | **−26,6%** (95% CI −29,0 … −23,9) |
| Yaşıl / Qırmızı / Bənövşəyi xətt | −46,7% / −15,5% / −23,7% |
| Ən çox itirən stansiyalar | 20 Yanvar −58%, İnşaatçılar −55%, Elmlər Akademiyası −54% |
| İtirilmiş gediş (15.08–31.10) | ≈ **12,8 mln** (CI 11,4–14,1) |
| Placebo testi (81 saxta tarix) | −7% … +3,5%; real effekt −27,6% |
| Data uzlaşması | 2025 cəmi rəsmi statistikadan cəmi +67 gediş fərqlənir |
| Anomaliyalar | 66 gün: 50-si bayram təqvimi ilə izah olunur, 16-sı izahsız |

![Faktiki və əks-faktual sərnişin axını](outputs/figures/06_counterfactual.png)

<details>
<summary>Stansiyalar üzrə təsir (DiD, 95% CI)</summary>

![Stansiyalar üzrə təsir](outputs/figures/07_station_effects.png)

</details>

## İnteraktiv dashboard
[![Şəbəkə KPI icmalı — Tableau Public](https://public.tableau.com/static/images/Da/Dashboard_17965685991430/bkKPIicmal/1.png)](https://public.tableau.com/app/profile/atilla.shirzad/viz/Dashboard_17965685991430/bkKPIicmal)

KPI kartları, gündəlik və aylıq trend, gün tipi, xətt × gün tipi və stansiyalar üzrə kəsiklər; xətt, tarix və stansiya filtrləri. Şəkilə klikləyin və ya [Tableau Public-də açın](https://public.tableau.com/app/profile/atilla.shirzad/viz/Dashboard_17965685991430/bkKPIicmal).

## Bu layihə vakansiyanın tələblərini necə əhatə edir
| Tələb | Harada |
|---|---|
| SQL | `sql/` – star-schema, view-lar, pəncərə funksiyaları, KPI-lar, data keyfiyyəti və ad-hoc sorğular |
| Python, statistika | `src/analysis.py`, notebook: HAC reqressiya, Mann-Whitney / Kruskal-Wallis, bootstrap, DiD, placebo, robust anomaliya, KMeans |
| KPI-lar | `docs/kpi_definitions.md`, `sql/02_kpis.sql` |
| Anomaliya və kök səbəb | notebook bölmə 7; xarici hadisələrlə tutuşdurma (`data/reference/external_events.csv`, hər sətirdə mənbə) |
| Təsir qiymətləndirməsi | notebook bölmə 6 (DiD, kontrfaktual, placebo) |
| İnteraktiv dashboard | [Tableau Public](https://public.tableau.com/app/profile/atilla.shirzad/viz/Dashboard_17965685991430/bkKPIicmal) · `dashboard/Dashboard.twbx` — "Şəbəkə KPI icmalı" (KPI kartları, gündəlik/aylıq trend, gün tipi, xətt və stansiya kəsikləri); təsir, stansiya və anomaliya dashboardlarının planı: `docs/tableau_dashboard_plan.md`, data: `outputs/tableau_data.xlsx` |
| Ad-hoc sorğular | `sql/04_adhoc_requests.sql`, notebook bölmə 9 |
| Data governance | `docs/data_dictionary.md` (metadata, data katalogu), `docs/data_quality_report.md`, `data/reference/station_master.csv` (golden record) |

## Struktur
```
data/raw/         orijinal fayllar (dəyişdirilmir)
data/reference/   station_master (golden record), təqvim, xarici hadisələr
data/processed/   metro.db (SQLite), fact_daily_trips.csv, dim_date.csv
sql/              01 indekslər+view · 02 KPI · 03 data keyfiyyəti · 04 ad-hoc
src/              metro_etl.py · analysis.py · run_sql.py · nb_runner.py · build_tableau_workbook.py
notebooks/        baku_metro_analysis.ipynb (icra olunmuş, şəkillərlə) · build_notebook.py · 00_title.md · 99_conclusions.md
outputs/          figures/ (10 qrafik) · tables/ (25 cədvəl) · tableau_ready.csv · tableau_data.xlsx
dashboard/        Dashboard.twbx (Tableau packaged workbook, data daxilində)
docs/             data lüğəti · KPI təriflər · data keyfiyyəti hesabatı · Tableau dashboard planı
```

## İşə salmaq
```bash
pip install -r requirements.txt
python src/metro_etl.py            # xam data -> metro.db + CSV
python src/run_sql.py              # SQL KPI-lar -> outputs/tables
python notebooks/build_notebook.py # notebook-u yenidən qurur və icra edir
python src/build_tableau_workbook.py   # Tableau üçün outputs/tableau_data.xlsx
```
Notebook `src/nb_runner.py` ilə icra olunur; adi Jupyter-də də açılır.

Dashboard: `dashboard/Dashboard.twbx` faylını Tableau Desktop və ya pulsuz Tableau Public ilə açın (data fayla daxildir, əlavə qoşulma lazım deyil).

## Metod (qısa)
- **Müqayisə edilə bilən şəbəkə:** 25 stansiya. Avtovağzal və Xocəsən 23.09.2026-dan ödənişsiz girişdir, kart doğrulaması yoxdur, ona görə datasetdə qeyd düşmür (ölçmə artefaktı).
- **DiD:** eyni həftə günü ilə (364 gün) illik müqayisə; bayram və ona bitişik günlər xaric. Effekt = orta log-YoY(sonra) − orta log-YoY(əvvəl); CI həftə üzrə bootstrap ilə.
- **Anomaliya:** gözlənilən = eyni həftə gününün ±3 həftəlik medianı; robust z = (qalıq − median) / (1,4826·MAD); |z| > 3,5.

## Məhdudiyyətlər
Eyni vaxtda baş verən dəyişikliklər (15.09 tədris ili və yeni intervallar, 23.09 ödənişsiz giriş, əlavə avtobus marşrutları) DiD ilə ayrıla bilmir. Xətt təyinatı analitik tərəfindən edilib (mənbədə yoxdur). "Gediş" giriş doğrulamasıdır, unikal sərnişin deyil. Data 2026-10-31-də bitir. Ətraflı: `notebooks/` sonundakı "Nəticələr".

## Mənbələr
- Bakı Metropoliteni, gündəlik gedişlər: opendata.az (2025, 2026 faylları)
- İstehsalat təqvimi (bayram günləri): opendata.az
- Rəsmi illik göstərici: Dövlət Statistika Komitəsi (abc.az nəşri), `src/metro_etl.py` içində URL ilə
- Hadisələr və mənbələr: `data/reference/external_events.csv`

---
**English summary.** Daily station-level Baku Metro ridership (2025-01 → 2026-10) is turned into a star-schema SQLite warehouse with a golden-record station master, reconciled to official totals (+67 trips on 226.8M). A seasonality-adjusted difference-in-differences (same-weekday YoY, bootstrap CI, placebo test) estimates the impact of the 15 Aug 2026 Red/Green line split: **−26.6% network ridership (CI −29.0…−23.9), −46.7% on the Green line, ≈12.8M trips lost**. Also included: SQL KPI layer, robust anomaly detection with external-event cross-checks, data-quality report, a notebook, and an interactive Tableau dashboard ([Tableau Public](https://public.tableau.com/app/profile/atilla.shirzad/viz/Dashboard_17965685991430/bkKPIicmal), source: `dashboard/Dashboard.twbx`).
