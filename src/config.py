import random

#Table Names
table_deliveries = 'deliveries'
table_fact_trips = 'fact_trips'
table_fact_deliveries = 'fact_deliveries'
table_control_table = 'control_table'
table_quarantine_deliveries_table = 'quarantine_deliveries'

#Materialized Views
materialized_views = ['trips_day', 'deliveries_day']

#Allowed Operators For queries.py
allowed_operators = {"=", ">", "<", ">=", "<=", "<>", "LIKE", "ILIKE", "IN", "IS NULL", "NOT LIKE", "NOT ILIKE", "NOT IN"}

#Conflict Keys
conflict_key_deliveries = 'delivery_id'
conflict_key_trips = 'trip_id'

#Categories List
depot_list = ['DEP-CABA', 'DEP-ROS', 'DEP-COR', 'DEP-MZA', 'DEP-LP']
driver_list = ['DRV-001', 'DRV-002', 'DRV-003', 'DRV-004', 'DRV-005', 'DRV-006']

#Vehicles
VEHICLE_PROFILE = {
    "small_van": {
        "distance_min_max_km": (30, 250),
        "km_per_liter": 12,
        "cost_per_km": 120,
        "fixed_cost": 3000,
        "max_kg": 600,
        "max_volume": 3,
    },
    "large_van": {
        "distance_min_max_km": (80, 600),
        "km_per_liter": 9,
        "cost_per_km": 180,
        "fixed_cost": 6000,
        "max_kg": 1400,
        "max_volume": 10,
    },
    "truck": {
        "distance_min_max_km": (200, 1400),
        "km_per_liter": 3.5,
        "cost_per_km": 350,
        "fixed_cost": 15000,
        "max_kg": 8000,
        "max_volume": 40,
    },
}
FUEL_PRICE_PER_LITER = 1200

#Each vehicle always has the same type
VEHICLE_TYPE_BY_ID = {
    "VH-01": "small_van",
    "VH-02": "small_van",
    "VH-03": "small_van",
    "VH-04": "large_van",
    "VH-05": "large_van",
    "VH-06": "large_van",
    "VH-07": "truck",
    "VH-08": "truck",
}

vehicle_list = list(VEHICLE_TYPE_BY_ID)
vehicle_type_list = list(VEHICLE_PROFILE)

zone_list = ['ZONE-NORTE', 'ZONE-SUR', 'ZONE-ESTE', 'ZONE-OESTE', 'ZONE-CENTRO']
region_list = ['REG-AMBA', 'REG-LITORAL', 'REG-CUYO']
client_company_list = ['CLI-MELI', 'CLI-FARMA', 'CLI-RETAIL', 'CLI-FRIO']
invalid_client_company_list = ['CLI-REMI', 'CLI-YA', 'CLI-FOUR']
invalid_data_list = ['', ' ', '-', '..', '0/', 'N/A', 'null']