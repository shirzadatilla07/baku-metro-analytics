# Data lüğəti (metadata)

## Mənbələr
| Fayl | Mənbə | Dövr | Qeyd |
|---|---|---|---|
| `data/raw/passenger_2025.csv` | opendata.az, Bakı Metropoliteni – stansiyalar üzrə gündəlik gedişlər | 2025-01-01 → 2025-12-31 | `;` ayırıcı, CRLF |
| `data/raw/passenger_2026.csv` | eyni dataset | 2026-01-01 → 2026-10-31 | `,` ayırıcı, UTF-8 BOM, 4 boş əlavə sütun |
| `data/raw/istehsalat_tqvimi_2015_2026.csv` | İstehsalat təqvimi | 2015–2026 | yalnız qeyri-iş (bayram) günləri, tarix formatı `ay/gün/il` |
| `data/reference/external_events.csv` | əl ilə yığılmış, hər sətirdə mənbə URL | 2025–2026 | hadisələrin təsdiq statusu ayrıca sütunda |

Xam fayllar dəyişdirilmir; bütün çevrilmələr `src/metro_etl.py`-dədir.

## Star-schema (`data/processed/metro.db`, SQLite)
**`fact_trips`** – qranulyarlıq: 1 stansiya × 1 gün (17 986 sətir)
| Sütun | Tip | İzah |
|---|---|---|
| `date` | TEXT (ISO) | gün |
| `station_id` | TEXT | `S01…S27` (golden record) |
| `trips` | INTEGER | günlük giriş doğrulaması (kart/NFC); unikal sərnişin DEYİL |

**`dim_station`** (`data/reference/station_master.csv`)
| Sütun | İzah |
|---|---|
| `station_id` | sabit açar |
| `name_canonical` / `name_2026_variant` | 2025 və 2026 fayllarındakı yazılış (48 ad → 27 stansiya) |
| `line` | Red / Green / Purple – **analitik təyinatı**, mənbədə yoxdur; data sahibi ilə təsdiqlənməlidir |
| `is_comparable` | 1 = müqayisə edilə bilən şəbəkə (25 stansiya); 0 = Avtovağzal, Xocəsən |
| `comparability_note` | niyə xaric edilib |

**`dim_date`**: `dow` (0=bazar ertəsi), `is_weekend`, `is_holiday`, `holiday_name`, `holiday_group`, `day_type` (workday/saturday/sunday/holiday), `near_holiday` (±1 gün), `post_line_split` (≥ 2026-08-15).

**`ref_official_totals`**: rəsmi illik/aylıq cəmlər (Dövlət Statistika Komitəsi, abc.az məlumatı ilə) – uzlaşma üçün.

## Görünüşlər (SQL views)
`v_network_daily`, `v_fact_enriched`, `v_kpi_monthly`, `v_station_monthly`, `v_daytype_profile` – `sql/01…02`.

## Data katalogu (qısa)
- **Sahib:** Bakı Metropoliteni / opendata.az (təsdiq üçün)
- **Yenilənmə:** gündəlik (data 2026-10-31-də bitir)
- **Həssaslıq:** ictimai, şəxsi məlumat yoxdur
- **Məlum problemlər:** `docs/data_quality_report.md`
