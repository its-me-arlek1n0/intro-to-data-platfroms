\echo 'Количество строк во внешней и внутренней таблицах'
SELECT 'external' AS source, COUNT(*) AS rows FROM team11.team11_ext
UNION ALL
SELECT 'internal', COUNT(*) FROM team11.team11_taxi;

\echo 'Распределение основной таблицы по сегментам'
SELECT gp_segment_id, COUNT(*) AS rows
FROM team11.team11_taxi
GROUP BY gp_segment_id
ORDER BY gp_segment_id;

\echo 'Отношение максимального числа строк к минимальному'
SELECT ROUND(MAX(rows)::numeric / NULLIF(MIN(rows), 0), 6) AS skew
FROM (
    SELECT gp_segment_id, COUNT(*) AS rows
    FROM team11.team11_taxi
    GROUP BY gp_segment_id
) s;

\echo 'Полнота соединения со справочником'
SELECT COUNT(*) AS joined_rows
FROM team11.team11_taxi t
JOIN public.taxi_zones z ON z.location_id = t.pickup_zone_id;

\echo 'Размер таблиц по всем основным сегментам'
SELECT sotaidtablename AS table_name,
       sotaidtablesize AS table_bytes,
       sotaididxsize AS index_bytes,
       pg_size_pretty(sotaidtablesize + sotaididxsize) AS total_size
FROM gp_toolkit.gp_size_of_table_and_indexes_disk
WHERE sotaidschemaname = 'team11'
  AND sotaidtablename IN ('team11_taxi', 'team11_daily')
ORDER BY sotaidtablename;

\echo 'Сумма поездок и выручки в витрине'
SELECT SUM(trip_count) AS trip_count, SUM(revenue) AS revenue
FROM team11.team11_daily;
