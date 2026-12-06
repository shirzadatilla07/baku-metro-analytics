-- 02_kpis.sql  -  KPI view-ları (hesablama metodikası docs/kpi_definitions.md-də)
-- Bütün zaman müqayisələri "müqayisə edilə bilən şəbəkə" (is_comparable = 1, 25 stansiya) üzərindədir.

-- KPI: aylıq göstəricilər
--   avg_daily_trips      : günlük orta gediş sayı
--   avg_workday / avg_weekend : iş günü / istirahət günü (şənbə+bazar) orta göstəricisi (bayram günləri xaric)
--   weekend_to_workday   : istirahət / iş günü nisbəti
--   top5_share           : ən çox yüklənən 5 stansiyanın payı (konsentrasiya)
--   yoy_pct              : əvvəlki ilin eyni ayına nisbətən dəyişmə (təqvim ayı əsasında)
DROP VIEW IF EXISTS v_kpi_monthly;
CREATE VIEW v_kpi_monthly AS
WITH nd AS (
    SELECT n.date, n.trips_comparable AS trips, d.year, d.month, d.day_type
    FROM v_network_daily n JOIN dim_date d USING (date)
),
m AS (
    SELECT year, month,
           COUNT(*)                                                         AS days,
           SUM(trips)                                                       AS trips_total,
           AVG(trips)                                                       AS avg_daily,
           AVG(CASE WHEN day_type = 'workday' THEN trips END)               AS avg_workday,
           AVG(CASE WHEN day_type IN ('saturday','sunday') THEN trips END)  AS avg_weekend
    FROM nd GROUP BY year, month
),
st AS (
    SELECT d.year, d.month, f.station_id, SUM(f.trips) AS t
    FROM fact_trips f
    JOIN dim_station s USING (station_id)
    JOIN dim_date d USING (date)
    WHERE s.is_comparable = 1
    GROUP BY d.year, d.month, f.station_id
),
rk AS (
    SELECT year, month, t, RANK() OVER (PARTITION BY year, month ORDER BY t DESC) AS r FROM st
),
top5 AS (SELECT year, month, SUM(t) AS t5 FROM rk WHERE r <= 5 GROUP BY year, month)
SELECT m.year, m.month, m.days, m.trips_total,
       ROUND(m.avg_daily, 0)                                    AS avg_daily_trips,
       ROUND(m.avg_workday, 0)                                  AS avg_workday,
       ROUND(m.avg_weekend, 0)                                  AS avg_weekend,
       ROUND(m.avg_weekend * 1.0 / m.avg_workday, 3)            AS weekend_to_workday,
       ROUND(top5.t5 * 1.0 / m.trips_total, 4)                  AS top5_share,
       ROUND((m.avg_daily * 1.0 / p.avg_daily - 1) * 100, 1)    AS yoy_pct
FROM m
JOIN top5 USING (year, month)
LEFT JOIN m p ON p.year = m.year - 1 AND p.month = m.month;

-- KPI: stansiya x ay (heatmap və paylar üçün)
DROP VIEW IF EXISTS v_station_monthly;
CREATE VIEW v_station_monthly AS
SELECT s.station_id, s.name_display AS station, s.line, d.year, d.month,
       COUNT(*)                 AS days_reported,
       ROUND(AVG(f.trips), 0)   AS avg_daily_trips,
       SUM(f.trips)             AS trips_total
FROM fact_trips f
JOIN dim_station s USING (station_id)
JOIN dim_date d USING (date)
GROUP BY s.station_id, s.name_display, s.line, d.year, d.month;

-- KPI: gün tipinə görə orta (iş / şənbə / bazar / bayram) - yalnız dəyişiklikdən əvvəlki dövr
DROP VIEW IF EXISTS v_daytype_profile;
CREATE VIEW v_daytype_profile AS
SELECT d.day_type, COUNT(*) AS days, ROUND(AVG(n.trips_comparable), 0) AS avg_trips,
       ROUND(AVG(n.trips_comparable) * 1.0 /
             (SELECT AVG(n2.trips_comparable) FROM v_network_daily n2 JOIN dim_date d2 USING (date)
              WHERE d2.day_type = 'workday' AND d2.post_line_split = 0), 3) AS ratio_to_workday
FROM v_network_daily n JOIN dim_date d USING (date)
WHERE d.post_line_split = 0
GROUP BY d.day_type;
