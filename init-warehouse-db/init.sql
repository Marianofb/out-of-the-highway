CREATE TABLE fact_trips (
    trip_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trip_id TEXT UNIQUE NOT NULL,
    trip_date DATE NOT NULL,
    departure_time TIME NOT NULL,
    depot_id TEXT NOT NULL,
    driver_id TEXT NOT NULL,
    vehicle_id TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    km_realized FLOAT NOT NULL,
    km_planned FLOAT,
    fuel_liters FLOAT,
    trip_cost FLOAT NOT NULL,
    weight_kg FLOAT,
    volume_load FLOAT,
    temp_min_c FLOAT,
    temp_max_c FLOAT
);

CREATE TABLE fact_deliveries (
    delivery_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trip_key BIGINT REFERENCES fact_trips(trip_key),
    delivery_id TEXT UNIQUE NOT NULL,
    zone_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    client_company_id TEXT,
    arrival_datetime_real TIMESTAMP,
    arrival_datetime_eta TIMESTAMP,
    packages_assigned INT NOT NULL,
    packages_delivered INT NOT NULL,
    packages_returned INT NOT NULL,
    packages_damaged INT NOT NULL,
    delivery_attempts INT NOT NULL
);

CREATE TABLE quarantine_deliveries (
    quarantine_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    delivery_id TEXT UNIQUE NOT NULL,
    trip_date DATE,
    departure_time TIME,
    arrival_datetime_real TIMESTAMP,
    arrival_datetime_eta TIMESTAMP,
    depot_id TEXT,
    zone_id TEXT,
    region_id TEXT,
    client_company_id TEXT,
    driver_id TEXT,
    vehicle_id TEXT,
    vehicle_type TEXT,
    packages_assigned INT,
    packages_delivered INT,
    packages_returned INT,
    packages_damaged INT,
    delivery_attempts INT,
    km_realized FLOAT,
    km_planned FLOAT,
    fuel_liters FLOAT,
    trip_cost FLOAT,
    weight_kg FLOAT,
    volume_load FLOAT,
    temp_min_c FLOAT,
    temp_max_c FLOAT,
    trip_id TEXT,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ
);

CREATE TABLE control_table(
    id INT PRIMARY KEY DEFAULT 1,
    last_timestamp_watermark TIMESTAMPTZ,
    CONSTRAINT chk_pk CHECK (id = 1)
);

INSERT INTO control_table (id, last_timestamp_watermark) VALUES (1, '1900-01-01');

CREATE MATERIALIZED VIEW trips_day AS
SELECT
    t.trip_date,
    t.driver_id,
    t.depot_id,
    t.vehicle_type,
    COUNT(*) AS total_trips,
    SUM(t.trip_cost) AS total_trips_cost,
    SUM(t.km_realized) AS total_real_km,
    SUM(t.km_planned) AS total_estimated_km,
    SUM(t.fuel_liters) AS total_fuel_liters,
    SUM(t.weight_kg) AS total_weight_kgs,
    SUM(t.volume_load) AS total_volume_load
FROM fact_trips t
GROUP BY 
    t.trip_date,
    t.driver_id,
    t.depot_id,
    t.vehicle_type
WITH NO DATA;

CREATE MATERIALIZED VIEW deliveries_day AS
SELECT 
    t.trip_date AS _date,
    t.driver_id,
    d.client_company_id,
    d.zone_id,
    d.region_id,
    COUNT(*) AS total_deliveries,
    COUNT(*) FILTER (WHERE d.delivery_attempts = 1) AS total_first_attempt,
    COUNT(*) FILTER (WHERE d.arrival_datetime_real > d.arrival_datetime_eta) AS total_delayed_deliveries,
    COUNT(*) FILTER (WHERE d.arrival_datetime_real <= d.arrival_datetime_eta) AS total_arrived_on_time,
    SUM(d.delivery_attempts) AS total_delivery_attempts,
    SUM(d.packages_assigned) AS total_packages_assigned,
    SUM(d.packages_delivered) AS total_packages_delivered,
    SUM(d.packages_returned) AS total_packages_returned,
    SUM(d.packages_damaged) AS total_packages_damaged
FROM fact_deliveries d
INNER JOIN fact_trips t
    ON d.trip_key = t.trip_key
GROUP BY 
    t.trip_date,
    t.driver_id,
    d.client_company_id,
    d.zone_id, 
    d.region_id
WITH NO DATA;

CREATE VIEW trips_kpis AS
SELECT
    trip_date,
    driver_id,
    depot_id,
    vehicle_type,
    (total_trips_cost::FLOAT / NULLIF(total_real_km::FLOAT, 0)) AS cost_per_km,
    (total_trips_cost::FLOAT / NULLIF(total_weight_kgs::FLOAT, 0)) AS cost_per_kg,
    (total_fuel_liters::FLOAT / NULLIF(total_real_km::FLOAT, 0)) AS fuel_per_km,
    ((total_real_km::FLOAT - total_estimated_km::FLOAT) / NULLIF(total_estimated_km::FLOAT, 0)) AS km_deviation
FROM trips_day;

CREATE VIEW deliveries_kpis AS
SELECT
    _date,
    driver_id,
    client_company_id,
    zone_id,
    region_id,
    (total_packages_delivered::FLOAT / NULLIF(total_packages_assigned::FLOAT, 0)) AS delivery_success_rate,
    (total_first_attempt::FLOAT / NULLIF(total_deliveries::FLOAT, 0)) AS delivered_on_first_attempt_rate,
    (total_packages_returned::FLOAT / NULLIF(total_packages_assigned::FLOAT, 0)) AS return_rate,
    (total_packages_damaged::FLOAT / NULLIF(total_packages_assigned::FLOAT, 0)) AS damaged_rate,
    (total_arrived_on_time::FLOAT / NULLIF(total_deliveries::FLOAT, 0)) AS arrived_on_time_rate,
    (total_delayed_deliveries::FLOAT / NULLIF(total_deliveries::FLOAT, 0)) AS delayed_rate,
    (total_delivery_attempts::FLOAT / NULLIF(total_deliveries::FLOAT, 0)) AS avg_attempts_per_delivery
FROM deliveries_day;

