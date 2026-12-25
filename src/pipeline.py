import psycopg
import polars as pl
import database 
import queries
import validation
import config

def split_deliveries_write_and_refresh(conflict_key:str):
    with database.get_connection("WAREHOUSE_DATABASE_URL") as conn_warehouse:
        df_control_table:pl.DataFrame = get_df_control_table(conn_warehouse)

    with database.get_connection("CLIENT_DATABASE_URL") as conn_client:
        df_deliveries:pl.DataFrame = get_deliveries_df(conn_client, df_control_table)

    with database.get_connection("WAREHOUSE_DATABASE_URL") as conn_warehouse:
        df_valid_deliveries = validation.schema_deliveries_df().validate(check_obj=df_deliveries, lazy=True)
        df_quarantine_deliveries = build_df_quarantine_deliveries(df_deliveries, df_valid_deliveries, conflict_key)
        reconcile_deliveries(df_deliveries, df_valid_deliveries, df_quarantine_deliveries)
        update_quarantine_deliveries(conn_warehouse, df_quarantine_deliveries)
        df_fact_trips = build_df_fact_trips(df_valid_deliveries)
        update_fact_trips(conn_warehouse, df_fact_trips)
        df_fact_deliveries = build_df_fact_deliveries(conn_warehouse, df_valid_deliveries)
        update_fact_deliveries(conn_warehouse, df_fact_deliveries)
        update_control_table_watermark(conn_warehouse, df_deliveries)
    
    with database.get_connection("WAREHOUSE_DATABASE_URL") as conn_warehouse:
        refresh_mat_views(conn_warehouse)


def reconcile_deliveries(df_deliveries:pl.DataFrame, df_valid_deliveries:pl.DataFrame, df_quarantine:pl.DataFrame):
    df_union : pl.DataFrame = pl.concat([df_valid_deliveries, df_quarantine])
    if (df_deliveries.height != df_union.height):
        raise ValueError("valid_deliveries + quarantine do not add up to source_deliveries")
    
def refresh_mat_views(conn_warehouse:psycopg.Connection):
    for mat_view in config.materialized_views:
        query = queries.generate_refresh_matview_query(mat_view)
        conn_warehouse.execute(params=None, query=query)

def build_df_fact_trips(df_valid_deliveries:pl.DataFrame) -> pl.DataFrame:
    if(df_valid_deliveries.is_empty()):
        return df_valid_deliveries
    
    #First we create the query for the trips and insert them into the table
    df_fact_trips = df_valid_deliveries.select([
        'trip_id', 
        'trip_date', 
        'departure_time', 
        'depot_id', 
        'driver_id', 
        'vehicle_id', 
        'vehicle_type',
        'km_realized',
        'km_planned',
        'fuel_liters',
        'trip_cost',
        'weight_kg',
        'volume_load',
        'temp_min_c',
        'temp_max_c'    
        ]).unique(
            subset='trip_id',
        )

    return df_fact_trips

def build_df_fact_deliveries(conn_warehouse : psycopg.Connection, df_valid_deliveries:pl.DataFrame) -> pl.DataFrame:
    df_mapped_fact_trips_keys:pl.DataFrame = get_df_fact_trips_keys(conn_warehouse)

    if (df_valid_deliveries.is_empty() or df_mapped_fact_trips_keys.is_empty()):
        return df_valid_deliveries
    
    #To link the deliveries to the trip we look for the trip_id that this delivery is part of, using inner join function.
    #After we found the right trip for the delivery, we drop the trip_id and we link the new trip_key with the delivery with a FK (foreing key)
    df_fact_deliveries = df_valid_deliveries.select([
        'delivery_id',
        'trip_id',
        'zone_id',
        'region_id',
        'client_company_id',
        'arrival_datetime_real',
        'arrival_datetime_eta',
        'packages_assigned',
        'packages_delivered',
        'packages_returned',
        'packages_damaged',
        'delivery_attempts'
        ]).join(
            other=df_mapped_fact_trips_keys,
            on="trip_id",
            how='inner'
        ).drop("trip_id")

    return df_fact_deliveries

def build_df_quarantine_deliveries(df_deliveries:pl.DataFrame, df_valid_deliveries:pl.DataFrame, conflict_key:str) -> pl.DataFrame:
    df_quarantine_deliveries:pl.DataFrame = df_deliveries.join(other=df_valid_deliveries, on=conflict_key,how='anti')
    return df_quarantine_deliveries

def update_fact_trips(conn_warehouse:psycopg.Connection, df_fact_trips:pl.DataFrame):
    if(df_fact_trips.is_empty()):
        return None
    
    #Insert the desired columns to the trips table
    df_trips_list_dicts = df_fact_trips.to_dicts()
    query_fact_trips = queries.generate_insert_query_list_dictionaries(table_name=config.table_fact_trips, list_dictionaries=df_trips_list_dicts, conflict_key=config.conflict_key_trips)
    conn_warehouse.cursor().executemany(query_fact_trips, df_trips_list_dicts)
    
def update_fact_deliveries(conn_warehouse:psycopg.Connection, df_fact_deliveries:pl.DataFrame):
    if(df_fact_deliveries.is_empty()):
            return None
    
    df_deliveries_list_dicts = df_fact_deliveries.to_dicts()
    query_fact_deliveries = queries.generate_insert_query_list_dictionaries(table_name=config.table_fact_deliveries, list_dictionaries=df_deliveries_list_dicts, conflict_key=config.conflict_key_deliveries)
    #Using the lists of dictionaries and the querys generated to insert each dataframe into their own table
    conn_warehouse.cursor().executemany(query_fact_deliveries, df_deliveries_list_dicts)

def update_quarantine_deliveries(conn_warehouse:psycopg.Connection, df_quarantine_deliveries:pl.DataFrame) -> pl.DataFrame:
    if(df_quarantine_deliveries.is_empty()):
        return None
    
    df_quarantine_deliveries_list_dicts = df_quarantine_deliveries.to_dicts()
    query_quarantine_deliveries = queries.generate_insert_query_list_dictionaries(table_name=config.table_quarantine_deliveries_table, list_dictionaries=df_quarantine_deliveries_list_dicts, conflict_key=config.conflict_key_deliveries)
    #Using the lists of dictionaries and the querys generated to insert each dataframe into their own table
    conn_warehouse.cursor().executemany(query_quarantine_deliveries, df_quarantine_deliveries_list_dicts)

    return df_quarantine_deliveries

def update_control_table_watermark(conn_warehouse: psycopg.Connection, df_deliveries_table:pl.DataFrame):
    if(df_deliveries_table.is_empty()):
        return None
    
    updated_at = get_deliveries_last_timestamp(df_deliveries_table)
    query = queries.generate_update_where(table_name=config.table_control_table, column_update='last_timestamp_watermark', column_condtion='id', operator='=')
    conn_warehouse.execute(query=query, params=(updated_at, 1))

def get_df_fact_trips_keys(conn_warehouse: psycopg.Connection) -> pl.DataFrame:
    #Mapping the trips keys and ids to join with the deliveries table so we can get the trip_key and assign it to the fact_deliveries foreign key
    trip_columns = ['trip_key', 'trip_id']
    df_mapped_fact_trips_keys = pl.read_database(
        query=queries.generate_select_columns(config.table_fact_trips, trip_columns),
        connection=conn_warehouse,
    )

    return df_mapped_fact_trips_keys

def get_deliveries_df(conn_client: psycopg.Connection, df_control_table:pl.DataFrame) -> pl.DataFrame:
    if(df_control_table.is_empty()):
        return df_control_table
    
    control_table_watermark = get_control_table_watermark(df_control_table)
    df_deliveries = pl.read_database(
                    query=queries.generate_select_all_where(config.table_deliveries, "updated_at >= %(control_table_watermark)s"),
                    connection=conn_client,
                    execute_options={"params": {"control_table_watermark": control_table_watermark}}
        )

    return df_deliveries

def get_df_control_table(conn_warehouse: psycopg.Connection) -> pl.DataFrame:
    df_control_table = pl.read_database(
        query=queries.generate_select_all(config.table_control_table),
        connection=conn_warehouse,
    )
    return df_control_table

def get_deliveries_last_timestamp(df_deliveries_table:pl.DataFrame):
    if(df_deliveries_table.is_empty()):
        return None
    
    updated_at = df_deliveries_table.select(pl.max('updated_at')).item()
    return updated_at

def get_control_table_watermark(df_control_table:pl.DataFrame):
    if(df_control_table.is_empty()):
        return None
    
    last_timestamp_watermark = df_control_table.item(0, 'last_timestamp_watermark')
    return last_timestamp_watermark 
    
if __name__ == '__main__':
    print("split_deliveries_and_write: \n", split_deliveries_write_and_refresh(conflict_key=config.conflict_key_deliveries))
