import pytest

@pytest.fixture
def valid_delivery() -> dict:
    delivery = {
                "delivery_id" : "D1",
                "trip_date" : "2026-11-02",
                "departure_time" : "17:04:12.307Z",
                "arrival_datetime_real" : "2026-11-03T19:28:12.307Z",
                "arrival_datetime_eta" : "2026-11-06T00:07:12.307Z",
                "depot_id" : "DEP-CABA",
                "zone_id" : "ZONE-SUR",
                "region_id" : "REG-LITORAL",
                "client_company_id" : "CLI-RETAIL",
                "driver_id" : "DRV-003",
                "vehicle_id" : "VH-02",
                "vehicle_type" : "Chevrolet Silverado 1500",
                "packages_assigned" : 95,
                "packages_delivered" : 46,
                "packages_returned" : 46,
                "packages_damaged" : 3,
                "delivery_attempts" : 2,
                "km_realized" : 1314.0,
                "km_planned" : 1450.0,
                "fuel_liters" : 15.0,
                "trip_cost" : 957939.0,
                "weight_kg" : 67.78530363517169,
                "volume_load" : 9.183719658698685,
                "temp_min_c" : 6.898482972720403,
                "temp_max_c" : 14.977985429713616,
                "trip_id" : "T1",
                "created_at" : "2026-11-14T20:04:12.307Z",
                "updated_at" : "2026-11-14T20:04:12.307Z"
            }
    
    return delivery

@pytest.fixture
def invalid_delivery_negative_assigned_package(valid_delivery) -> dict:
    return {**valid_delivery, "packages_assigned": -15, "delivery_id" : "D10",}

@pytest.fixture
def invalid_delivery_wrong_vehicle_type(valid_delivery) -> dict:
    return {**valid_delivery, "vehicle_type": "No Type", "delivery_id" : "D20",}