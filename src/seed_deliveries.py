#seed_deliveries.py
import random
import uuid
import datetime as dt
import polars as pl
import database
import queries
import config

def seed(total_trips:int, total_deliveries_per_trip:int, clonfict_key:str) -> None:
    if(database.is_table_empty('CLIENT_DATABASE_URL', config.table_deliveries)):
        print('Seeding client database: ')
        list_dictionaries = generate_seed_records_list_dictionaries(total_trips, total_deliveries_per_trip, False)
        query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=clonfict_key)
        database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
        print("Total records seeded: ", len(list_dictionaries))
    else:
        print("Seed of the client database already done...")

def add_new_records(total_trips:int, total_deliveries_per_trip:int, conflict_key:str, with_chance_errors:bool) -> None:
    print('Adding more records to the client database: ')
    list_dictionaries = generate_seed_records_list_dictionaries(total_trips, total_deliveries_per_trip, with_chance_errors)

    if(len(list_dictionaries) == 0):
        return None

    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=conflict_key)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    print("Total new records added: ", len(list_dictionaries))

def update_random_deliveries_packages_amount(total_randoms:int, conflict_key:str) -> None:
    df_random_deliveries:pl.DataFrame = get_random_deliveries(total_randoms)
    if(df_random_deliveries.is_empty() == False):
        df_random_deliveries_list_dicts = df_random_deliveries.to_dicts()
        print('Updating random records to the client database: ')
        for i in range(len(df_random_deliveries)):
            packages_assigned = random.randint(20,100)
            packages_damaged = round(packages_assigned * random.uniform(0, 0.02))
            packages_returned = round(packages_assigned * random.uniform(0, 0.10))
            packages_delivered = packages_assigned - packages_damaged - packages_returned
            now = dt.datetime.now(dt.timezone.utc)

            df_random_deliveries_list_dicts[i]["packages_delivered"] = packages_delivered
            df_random_deliveries_list_dicts[i]["packages_returned"] = packages_returned
            df_random_deliveries_list_dicts[i]["packages_damaged"] = packages_damaged
            df_random_deliveries_list_dicts[i]["packages_assigned"] = packages_assigned
            df_random_deliveries_list_dicts[i]["updated_at"] = now

        query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=df_random_deliveries_list_dicts, conflict_key=conflict_key)
        database.executemany('CLIENT_DATABASE_URL',query, df_random_deliveries_list_dicts)
        print("Total updated records: ", len(df_random_deliveries_list_dicts))
    else:
        print('Client database is empty: no records to update ')

def get_random_deliveries(total_randoms:int) -> pl.DataFrame:
    with database.get_connection('CLIENT_DATABASE_URL') as conn_client:
        df_random_deliveries =  pl.read_database(
                                query=queries.generate_select_random(config.table_deliveries),
                                connection=conn_client,
                                execute_options={"params": (total_randoms, )}
                )

    return df_random_deliveries

def generate_seed_records_list_dictionaries(total_trips:int, total_deliveries_per_trip:int, with_chance_errors:bool) -> list:
    list_dictionaries = []
    for t in range(total_trips):
        trip_datetime = generate_random_datetime()
        trip = generate_trip(trip_datetime, with_chance_errors)
        for d in range(total_deliveries_per_trip):
            delivery = generate_delivery(trip_datetime, with_chance_errors)
            list_dictionaries.append({**trip, **delivery})
    return list_dictionaries

def generate_trip(trip_datetime:dt.datetime, with_chance_errors:bool) -> dict:
    if(with_chance_errors == False):
        vehicle_id = random.choice(config.vehicle_list)
        vehicle_type = config.VEHICLE_TYPE_BY_ID[vehicle_id]
        profile = config.VEHICLE_PROFILE[vehicle_type]

        km_planned = random.uniform(*profile["distance_min_max_km"])
        km_realized = km_planned * random.uniform(0.95, 1.20)
        fuel_liters = km_realized / profile["km_per_liter"] * random.uniform(0.9, 1.1)
        trip_cost = profile["fixed_cost"] + profile["cost_per_km"] * km_realized + config.FUEL_PRICE_PER_LITER * fuel_liters

        trip = {
            "trip_id" : str(uuid.uuid4()),
            "trip_date": trip_datetime.date(),
            "departure_time": trip_datetime.time(),
            "depot_id": random.choice(config.depot_list),
            "driver_id": random.choice(config.driver_list),
            "vehicle_id": vehicle_id,
            "vehicle_type": vehicle_type,
            "km_realized": km_realized,
            "km_planned": km_planned,
            "fuel_liters": fuel_liters,
            "trip_cost": trip_cost,
            "weight_kg": profile["max_kg"] * random.uniform(0.4, 0.95),
            "volume_load": profile["max_volume"] * random.uniform(0.4, 0.95),
            "temp_min_c": random.uniform(1.0, 9.0),
            "temp_max_c": random.uniform(11.0, 15.5),
        }

        return trip
    else:
        trip = {
            "trip_id" : str(uuid.uuid4()),
            "trip_date": trip_datetime.date(),
            "departure_time": trip_datetime.time(),
            "depot_id": random.choice(config.depot_list + config.invalid_data_list),
            "driver_id": random.choice(config.driver_list + config.invalid_data_list),
            "vehicle_id": random.choice(config.vehicle_list + config.invalid_data_list),
            "vehicle_type": random.choice(config.vehicle_type_list + config.invalid_data_list),
            "km_planned": random.randint(-1500, 1500),
            "km_realized": random.randint(-1500, 1500),
            "fuel_liters": random.randint(-150, 150),
            "trip_cost": random.randint(-30000, 30000),
            "weight_kg": random.uniform(-150, 150),
            "volume_load": random.uniform(-50, 50),
            "temp_min_c": random.uniform(-9.0, 0.9),
            "temp_max_c": random.uniform(-15.0, 15.0),
        }

        return trip

def generate_delivery(trip_datetime:dt.datetime, with_chance_errors:bool) -> dict:
    #Type of arrival time
    arrival_datetime_eta = (trip_datetime + get_timedelta_arrival_eta())
    arrival_datetime_real = (arrival_datetime_eta + get_timedelta_arrival_real())
    now = dt.datetime.now(dt.timezone.utc)

    if(with_chance_errors == False):
        #Type of packages
        packages_assigned = random.randint(20,100)
        packages_damaged = round(packages_assigned * random.uniform(0, 0.02))
        packages_returned = round(packages_assigned * random.uniform(0, 0.10))
        packages_delivered = packages_assigned - packages_damaged - packages_returned

        delivery = {
            "delivery_id" : str(uuid.uuid4()),
            "arrival_datetime_real": arrival_datetime_real,
            "arrival_datetime_eta": arrival_datetime_eta,
            "zone_id":random.choice(config.zone_list),
            "region_id":random.choice(config.region_list),
            "client_company_id":random.choice(config.client_company_list),
            "packages_assigned": packages_assigned,
            "packages_delivered":packages_delivered,
            "packages_returned": packages_returned,
            "packages_damaged": packages_damaged,
            "delivery_attempts":random.choices([1, 2, 3], weights=[80, 15, 5])[0],
            "created_at": now,
            "updated_at": now
            }

        return delivery
    else:
        delivery = {
            "delivery_id" : str(uuid.uuid4()),
            "arrival_datetime_real": arrival_datetime_real,
            "arrival_datetime_eta": arrival_datetime_eta,
            "zone_id":random.choice(config.zone_list + config.invalid_data_list),
            "region_id":random.choice(config.region_list + config.invalid_data_list),
            "client_company_id":random.choice(config.client_company_list + config.invalid_client_company_list),
            "packages_assigned":random.randint(0,100),
            "packages_delivered":random.randint(0,100),
            "packages_returned":random.randint(0,100),
            "packages_damaged":random.randint(0,100),
            "delivery_attempts":random.randint(-9,9),
            "created_at": now,
            "updated_at": now
            }

        return delivery

def generate_random_datetime() -> dt.timedelta:
    delta = dt.timedelta(days=random.randint(7,14), hours=random.randint(1,8), minutes=random.randint(0,60), seconds=0)
    datetime = dt.datetime.today() - delta
    return datetime

def get_timedelta_arrival_eta() -> dt.timedelta:
    return dt.timedelta(minutes=random.randint(120, 600))

def get_timedelta_arrival_real() -> dt.timedelta:
    delay_min, delay_max = random.choices([(-60, 0), (1, 60), (120, 1440)], weights=[80, 15, 5])[0]
    return dt.timedelta(minutes=random.randint(delay_min, delay_max))

if __name__ == '__main__':
    #add_new_records(10, 10, config.conflict_key_deliveries, False)
    add_new_records(2, 5, config.conflict_key_deliveries, True)
    #update_random_deliveries_packages_amount(10, config.conflict_key_deliveries)