CREATE TABLE team11.team11_daily AS
SELECT pickup_day,
       COUNT(*) AS trip_count,
       ROUND(SUM(amount_cents) / 100.0, 2) AS revenue,
       ROUND(AVG(trip_distance), 6) AS avg_distance
FROM team11.team11_taxi
GROUP BY pickup_day
DISTRIBUTED BY (pickup_day);

ANALYZE team11.team11_daily;

SELECT * FROM team11.team11_daily ORDER BY pickup_day;
