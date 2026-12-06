-- 04_adhoc_requests.sql  -  operativ (ad-hoc) sorğu nümunələri. Hər biri real biznes sualıdır.

-- name: adhoc_top10_busiest_station_days
-- Sual: "Ən yüklü 10 stansiya-gün hansılardır?"
SELECT f.date, s.name_display AS station, f.trips, d.day_type, d.holiday_group
FROM fact_trips f JOIN dim_station s USING (station_id) JOIN dim_date d USING (date)
ORDER BY f.trips DESC LIMIT 10;

-- name: adhoc_avg_workday_by_line_month
-- Sual: "Xətlər üzrə aylıq iş günü orta sərnişin sayı necə dəyişib?"
SELECT d.year, d.month, s.line, ROUND(SUM(f.trips) * 1.0 / COUNT(DISTINCT f.date), 0) AS avg_workday_line_total
FROM fact_trips f JOIN dim_station s USING (station_id) JOIN dim_date d USING (date)
WHERE d.day_type = 'workday' AND s.is_comparable = 1
GROUP BY d.year, d.month, s.line
ORDER BY d.year, d.month, s.line;

-- name: adhoc_station_change_after_split
-- Sual: "15 avqustdan sonra hansı stansiyalar ən çox itirib?" (sadə müqayisə: 15 iyul-14 avqust vs 15 avqust-22 sentyabr, yalnız iş günləri)
WITH pre AS (
    SELECT station_id, AVG(trips) AS a FROM fact_trips JOIN dim_date USING (date)
    WHERE date BETWEEN '2026-07-15' AND '2026-08-14' AND day_type = 'workday' GROUP BY station_id),
post AS (
    SELECT station_id, AVG(trips) AS a FROM fact_trips JOIN dim_date USING (date)
    WHERE date BETWEEN '2026-08-15' AND '2026-09-22' AND day_type = 'workday' GROUP BY station_id)
SELECT s.name_display AS station, s.line, ROUND(pre.a, 0) AS pre_avg, ROUND(post.a, 0) AS post_avg,
       ROUND((post.a / pre.a - 1) * 100, 1) AS change_pct
FROM pre JOIN post USING (station_id) JOIN dim_station s USING (station_id)
ORDER BY change_pct;

-- name: adhoc_weekend_ratio_by_station_2025
-- Sual: "Hansı stansiyalar 'istirahət günü stansiyası'dır?" (şənbə+bazar / iş günü, 2025)
SELECT s.name_display AS station, s.line,
       ROUND(AVG(CASE WHEN d.day_type IN ('saturday','sunday') THEN f.trips END), 0) AS avg_weekend,
       ROUND(AVG(CASE WHEN d.day_type = 'workday' THEN f.trips END), 0)              AS avg_workday,
       ROUND(AVG(CASE WHEN d.day_type IN ('saturday','sunday') THEN f.trips END) * 1.0 /
             AVG(CASE WHEN d.day_type = 'workday' THEN f.trips END), 3)               AS weekend_ratio
FROM fact_trips f JOIN dim_station s USING (station_id) JOIN dim_date d USING (date)
WHERE d.year = 2025
GROUP BY s.station_id, s.name_display, s.line
ORDER BY weekend_ratio DESC;

-- name: adhoc_holiday_effect
-- Sual: "Bayram qrupları üzrə şəbəkə orta sərnişin sayı iş gününə nisbətən nə qədərdir?" (dəyişiklikdən əvvəl)
SELECT d.holiday_group, COUNT(*) AS days, ROUND(AVG(n.trips_comparable), 0) AS avg_trips,
       ROUND(AVG(n.trips_comparable) * 1.0 /
             (SELECT AVG(n2.trips_comparable) FROM v_network_daily n2 JOIN dim_date d2 USING (date)
              WHERE d2.day_type = 'workday' AND d2.post_line_split = 0), 3) AS ratio_to_workday
FROM v_network_daily n JOIN dim_date d USING (date)
WHERE d.is_holiday = 1 AND d.post_line_split = 0
GROUP BY d.holiday_group
ORDER BY ratio_to_workday;
