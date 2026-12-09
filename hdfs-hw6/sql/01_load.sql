BEGIN;

CREATE READABLE EXTERNAL TABLE team11.team11_ext (
    pickup_day date,
    pickup_zone_id integer,
    passenger_count numeric,
    trip_distance numeric,
    amount_cents bigint,
    vendor_id integer,
    pickup_at timestamp,
    dropoff_at timestamp
)
LOCATION (:'gpfdist_url')
FORMAT 'CSV' (HEADER DELIMITER ',');

CREATE TABLE team11.team11_taxi (
    pickup_day date,
    pickup_zone_id integer,
    passenger_count numeric,
    trip_distance numeric,
    amount_cents bigint,
    vendor_id integer,
    pickup_at timestamp,
    dropoff_at timestamp
)
DISTRIBUTED BY (pickup_zone_id);

INSERT INTO team11.team11_taxi
SELECT * FROM team11.team11_ext;

COMMIT;

ANALYZE team11.team11_taxi;
