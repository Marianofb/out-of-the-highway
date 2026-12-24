import os
import pytest
from psycopg import sql
import queries, database, config, pipeline

@pytest.fixture
def test_client_db(monkeypatch):
    db_url = "postgresql://postgres:postgres@localhost:5436/test_client_db"
    monkeypatch.setenv("CLIENT_DATABASE_URL", db_url)
    return db_url

@pytest.fixture
def test_warehouse_db(monkeypatch):
    db_url = "postgresql://postgres:postgres@localhost:5435/test_warehouse_db"
    monkeypatch.setenv("WAREHOUSE_DATABASE_URL", db_url)
    return db_url

@pytest.fixture
def test_clean_test_dbs(test_client_db, test_warehouse_db):
    for var in ["CLIENT_DATABASE_URL", "WAREHOUSE_DATABASE_URL"]:
        assert "test_" in os.environ[var]

    database.execute("CLIENT_DATABASE_URL", "TRUNCATE deliveries;")
    database.execute("WAREHOUSE_DATABASE_URL", "TRUNCATE fact_trips, fact_deliveries, quarantine_deliveries;")
    database.execute("WAREHOUSE_DATABASE_URL", "UPDATE control_table SET last_timestamp_watermark = '1900-01-01' WHERE id = 1;")

def get_total_rows_table(db_url_key:str, table:str):
    with database.get_connection(db_url_key) as conn:
        with conn.cursor() as curs:
            query = queries.generate_count_table_rows_query(table)
            curs.execute(query)
            return curs.fetchone()[0]

def test_pipeline(test_clean_test_dbs, test_client_db, test_warehouse_db, valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    #First we seed the new records into the client database
    list_dictionaries = [
        valid_delivery,
        invalid_delivery_negative_assigned_package,
        {**valid_delivery, "trip_id" : "T1","delivery_id": "D2"},
        {**valid_delivery, "trip_id" : "T2","delivery_id": "D3"},
        {**valid_delivery, "trip_id" : "T2","delivery_id": "D4"},
        {**valid_delivery, "trip_id" : "T3","delivery_id": "D5"},
        invalid_delivery_wrong_vehicle_type   
    ]

    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=config.conflict_key_deliveries)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    assert get_total_rows_table("CLIENT_DATABASE_URL", config.table_deliveries) == 7
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_trips) == 3
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_deliveries) == 5
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_quarantine_deliveries_table) == 2

def test_pipeline_empty_input(test_clean_test_dbs, test_client_db, test_warehouse_db, valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    #First we seed the new records into the client database
    list_dictionaries = []
    
    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=config.conflict_key_deliveries)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    #We test the pipeline
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    assert get_total_rows_table("CLIENT_DATABASE_URL", config.table_deliveries) == 0
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_trips) == 0
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_deliveries) == 0
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_quarantine_deliveries_table) == 0
    with database.get_connection("WAREHOUSE_DATABASE_URL") as conn:
        watermark = conn.execute("SELECT last_timestamp_watermark FROM control_table WHERE id = 1").fetchone()[0]
    assert watermark.year == 1900  

def test_pipeline_invalid_input(test_clean_test_dbs, test_client_db, test_warehouse_db, valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    #First we seed the new records into the client database
    list_dictionaries = [
            invalid_delivery_negative_assigned_package,
            invalid_delivery_wrong_vehicle_type   
        ]
    
    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=config.conflict_key_deliveries)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    assert get_total_rows_table("CLIENT_DATABASE_URL", config.table_deliveries) == 2
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_trips) == 0
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_deliveries) == 0
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_quarantine_deliveries_table) == 2
    with database.get_connection("WAREHOUSE_DATABASE_URL") as conn:
        watermark = conn.execute("SELECT last_timestamp_watermark FROM control_table WHERE id = 1").fetchone()[0]
    assert watermark.year != 1900  

def test_pipeline_valid_input(test_clean_test_dbs, test_client_db, test_warehouse_db, valid_delivery):
    #First we seed the new records into the client database
    list_dictionaries = [
            {**valid_delivery, "trip_id" : "T1","delivery_id": "D30"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D31"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D32"},
            {**valid_delivery, "trip_id" : "T3","delivery_id": "33"}, 
        ]
    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=config.conflict_key_deliveries)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    assert get_total_rows_table("CLIENT_DATABASE_URL", config.table_deliveries) == 4
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_trips) == 3
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_deliveries) == 4
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_quarantine_deliveries_table) == 0


def test_pipeline_two_times_same_input(test_clean_test_dbs, test_client_db, test_warehouse_db, valid_delivery,):
    #First we seed the new records into the client database
    list_dictionaries = [
            {**valid_delivery, "trip_id" : "T1","delivery_id": "D30"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D31"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D32"},
            {**valid_delivery, "trip_id" : "T3","delivery_id": "33"}, 
        ]
    
    query = queries.generate_insert_query_list_dictionaries(table_name=config.table_deliveries, list_dictionaries=list_dictionaries, conflict_key=config.conflict_key_deliveries)
    database.executemany('CLIENT_DATABASE_URL',query, list_dictionaries)
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    #First run
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    #Second
    pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)
    assert get_total_rows_table("CLIENT_DATABASE_URL", config.table_deliveries) == 4
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_trips) == 3
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_fact_deliveries) == 4
    assert get_total_rows_table("WAREHOUSE_DATABASE_URL", config.table_quarantine_deliveries_table) == 0