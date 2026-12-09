\echo 'Запрос 1: поездки, выручка и средняя дистанция по дням'
SELECT pickup_day,
       COUNT(*) AS trip_count,
       ROUND(SUM(amount_cents) / 100.0, 2) AS revenue,
       ROUND(AVG(trip_distance), 6) AS avg_distance
FROM team11.team11_taxi
GROUP BY pickup_day
ORDER BY pickup_day;

\echo 'Запрос 2: десять зон посадки с наибольшим числом поездок'
SELECT z.location_id, z.borough, z.zone,
       COUNT(*) AS trip_count,
       ROUND(SUM(t.amount_cents) / 100.0, 2) AS revenue
FROM team11.team11_taxi t
JOIN public.taxi_zones z ON z.location_id = t.pickup_zone_id
GROUP BY z.location_id, z.borough, z.zone
ORDER BY trip_count DESC, z.location_id
LIMIT 10;
