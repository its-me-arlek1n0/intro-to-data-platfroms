SELECT COUNT(*) AS days,
       SUM(trip_count) AS trips,
       SUM(revenue) AS revenue
FROM team11.team11_daily;

SELECT pickup_day, trip_count, revenue
FROM team11.team11_daily
ORDER BY pickup_day;
