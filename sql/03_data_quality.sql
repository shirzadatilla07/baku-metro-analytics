-- 03_data_quality.sql  -  data keyfiyyəti yoxlamaları. Hər sorğu "-- name:" ilə başlayır.

-- name: dq_completeness_by_station
-- Gözlənilən = 2025-01-01..2026-10-31 arası hər gün x hər stansiya. Çatışmayan qeydlər stansiya üzrə.
WITH RECURSIVE days(d) AS (
    SELECT MIN(date) FROM dim_date
    UNION ALL SELECT date(d, '+1 day') FROM days WHERE d < (SELECT MAX(date) FROM dim_date)
),
grid AS (SELECT d AS date, station_id FROM days CROSS JOIN dim_station)
SELECT s.name_display AS station, s.line,
       COUNT(*)                                   AS expected_rows,
       SUM(CASE WHEN f.trips IS NULL THEN 1 ELSE 0 END) AS missing_rows,
       MAX(f.date)                                AS last_reported_date
FROM grid g
JOIN dim_station s USING (station_id)
LEFT JOIN fact_trips f ON f.date = g.date AND f.station_id = g.station_id
GROUP BY s.station_id, s.name_display, s.line
HAVING missing_rows > 0;

-- name: dq_duplicates
SELECT COUNT(*) AS duplicate_station_days FROM (
    SELECT date, station_id FROM fact_trips GROUP BY date, station_id HAVING COUNT(*) > 1);

-- name: dq_non_positive
SELECT COUNT(*) AS non_positive_values FROM fact_trips WHERE trips <= 0;

-- name: dq_extreme_low_values
-- Stansiyanın öz medianının 5%-indən aşağı gündəlik dəyərlər (yalnız median >= 1000 olan stansiyalar)
WITH med AS (
    SELECT station_id, AVG(trips) AS avg_trips FROM fact_trips GROUP BY station_id
)
SELECT f.date, s.name_display AS station, f.trips, ROUND(m.avg_trips, 0) AS station_avg
FROM fact_trips f
JOIN med m USING (station_id)
JOIN dim_station s USING (station_id)
WHERE m.avg_trips >= 1000 AND f.trips < 0.05 * m.avg_trips
ORDER BY f.date;

-- name: dq_station_name_variants
-- Master data: eyni stansiya üçün fərqli yazılışlar (xam adlar -> vahid station_id)
SELECT s.station_id, s.name_canonical, GROUP_CONCAT(DISTINCT f.station_raw) AS raw_variants,
       COUNT(DISTINCT f.station_raw) AS n_variants
FROM fact_trips f JOIN dim_station s USING (station_id)
GROUP BY s.station_id, s.name_canonical
ORDER BY n_variants DESC, s.station_id;

-- name: dq_reconciliation_official
-- Uzlaşdırma: dataset cəmi vs Dövlət Statistika Komitəsinin açıqladığı rəqəm
SELECT r.period_start, r.period_end, r.official_passengers,
       (SELECT SUM(trips) FROM fact_trips WHERE date BETWEEN r.period_start AND r.period_end) AS dataset_total,
       (SELECT SUM(trips) FROM fact_trips WHERE date BETWEEN r.period_start AND r.period_end) - r.official_passengers AS diff,
       ROUND(((SELECT SUM(trips) FROM fact_trips WHERE date BETWEEN r.period_start AND r.period_end) * 1.0
              / r.official_passengers - 1) * 100, 5) AS diff_pct
FROM ref_official_totals r;

-- name: dq_calendar_coverage
SELECT year, SUM(is_holiday) AS holiday_days_in_data_window, SUM(is_shifted_day_off) AS shifted_days_off
FROM dim_date GROUP BY year;
