-- 01_indexes_views.sql
-- İndekslər və təməl view-lar. Cədvəllər: dim_station, dim_date, fact_trips, ref_official_totals
-- (metro_etl.py tərəfindən yaradılır).

CREATE UNIQUE INDEX IF NOT EXISTS ux_fact_date_station ON fact_trips (date, station_id);
CREATE INDEX IF NOT EXISTS ix_fact_station ON fact_trips (station_id);
CREATE UNIQUE INDEX IF NOT EXISTS ux_dim_date ON dim_date (date);

-- Şəbəkə səviyyəsində gündəlik cəm.
--   trips_all         : həmin gün hesabat verən bütün stansiyaların cəmi
--   trips_comparable  : yalnız tam hesabat verən 25 stansiyanın cəmi (zaman müqayisəsi üçün KPI-ın əsası)
DROP VIEW IF EXISTS v_network_daily;
CREATE VIEW v_network_daily AS
SELECT f.date,
       SUM(f.trips)                                              AS trips_all,
       COUNT(*)                                                  AS stations_reported,
       SUM(CASE WHEN s.is_comparable = 1 THEN f.trips ELSE 0 END) AS trips_comparable
FROM fact_trips f
JOIN dim_station s USING (station_id)
GROUP BY f.date;

-- Stansiya + təqvim ilə zənginləşdirilmiş fakt (ad-hoc sorğular üçün rahat baxış).
DROP VIEW IF EXISTS v_fact_enriched;
CREATE VIEW v_fact_enriched AS
SELECT f.date, f.station_id, s.name_display AS station, s.line, s.is_comparable,
       f.trips, d.year, d.month, d.dow, d.day_type, d.holiday_group, d.post_line_split
FROM fact_trips f
JOIN dim_station s USING (station_id)
JOIN dim_date d USING (date);
