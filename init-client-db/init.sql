CREATE TABLE deliveries (
    delivery_id TEXT PRIMARY KEY,
    trip_date DATE NOT NULL,
    departure_time TIME NOT NULL,
    arrival_datetime_real TIMESTAMP,
    arrival_datetime_eta TIMESTAMP,
    depot_id TEXT NOT NULL,
    zone_id TEXT NOT NULL,
    region_id TEXT NOT NULL,
    client_company_id TEXT,
    driver_id TEXT NOT NULL,
    vehicle_id TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    packages_assigned INT NOT NULL,
    packages_delivered INT NOT NULL,
    packages_returned INT NOT NULL,
    packages_damaged INT NOT NULL,
    delivery_attempts INT NOT NULL,
    km_realized FLOAT NOT NULL,
    km_planned FLOAT,
    fuel_liters FLOAT,
    trip_cost FLOAT NOT NULL,
    weight_kg FLOAT,
    volume_load FLOAT,
    temp_min_c FLOAT,
    temp_max_c FLOAT,
    trip_id TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_trip_id ON deliveries (trip_id);

CREATE INDEX idx_created_at ON deliveries (created_at);

CREATE INDEX idx_updated_at ON deliveries (updated_at);