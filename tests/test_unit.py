import pytest
import polars as pl
import validation, pipeline, config

def test_valid_delivery(valid_delivery):
    df : pl.DataFrame = pl.DataFrame(valid_delivery)
    result : pl.DataFrame = validation.schema_deliveries_df().validate(check_obj=df, lazy=True)
    assert result.is_empty() == False

def test_delivery_negative_assigned_package(invalid_delivery_negative_assigned_package):
    df : pl.DataFrame = pl.DataFrame(invalid_delivery_negative_assigned_package)
    result : pl.DataFrame = validation.schema_deliveries_df().validate(check_obj=df, lazy=True)
    assert result.is_empty() == True

def test_delivery_wrong_vehicle_type(invalid_delivery_wrong_vehicle_type):
    df : pl.DataFrame = pl.DataFrame(invalid_delivery_wrong_vehicle_type)
    result : pl.DataFrame = validation.schema_deliveries_df().validate(check_obj=df, lazy=True)
    assert result.is_empty() == True

def test_valid_quarantine(valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    df_deliveries = pl.DataFrame([
        valid_delivery,
        invalid_delivery_negative_assigned_package,
        invalid_delivery_wrong_vehicle_type
    ])

    df_valid_deliveries = validation.schema_deliveries_df().validate(check_obj=df_deliveries, lazy=True)
    df_quarantine = pipeline.build_df_quarantine_deliveries(df_deliveries=df_deliveries, df_valid_deliveries=df_valid_deliveries, conflict_key=config.conflict_key_deliveries)

    assert df_quarantine.height == 2

def test_unique_trips(valid_delivery):
    df_deliveries = pl.DataFrame([
        valid_delivery,
        {**valid_delivery, "trip_id" : "T1","delivery_id": "D2"},
        {**valid_delivery, "trip_id" : "T2","delivery_id": "D3"},
        {**valid_delivery, "trip_id" : "T2","delivery_id": "D4"},
        {**valid_delivery, "trip_id" : "T3","delivery_id": "D5"},
    ])

    df_fact_trips = pipeline.build_df_fact_trips(df_deliveries)
    assert df_fact_trips.height == 3

def test_reconcile_deliveries(valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    df_deliveries = pl.DataFrame([
            valid_delivery,
            invalid_delivery_negative_assigned_package,
            {**valid_delivery, "trip_id" : "T1","delivery_id": "D2"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D3"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D4"},
            {**valid_delivery, "trip_id" : "T3","delivery_id": "D5"},
            invalid_delivery_wrong_vehicle_type
        ])
    
    df_valid_deliveries = validation.schema_deliveries_df().validate(check_obj=df_deliveries, lazy=True)
    df_quarantine = pipeline.build_df_quarantine_deliveries(df_deliveries=df_deliveries, df_valid_deliveries=df_valid_deliveries, conflict_key=config.conflict_key_deliveries)

    pipeline.reconcile_deliveries(df_deliveries, df_valid_deliveries, df_quarantine)

def test_reconcile_deliveries_raise_ValueError(valid_delivery, invalid_delivery_negative_assigned_package, invalid_delivery_wrong_vehicle_type):
    df_deliveries = pl.DataFrame([
            valid_delivery,
            {**valid_delivery, "trip_id" : "T1","delivery_id": "D2"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D3"},
            {**valid_delivery, "trip_id" : "T2","delivery_id": "D4"},
            {**valid_delivery, "trip_id" : "T3","delivery_id": "D5"},
            invalid_delivery_wrong_vehicle_type,
            invalid_delivery_negative_assigned_package
        ])
    
    df_valid_deliveries = validation.schema_deliveries_df().validate(check_obj=df_deliveries, lazy=True)
    df_quarantine = pipeline.build_df_quarantine_deliveries(df_deliveries=df_deliveries, df_valid_deliveries=df_valid_deliveries, conflict_key=config.conflict_key_deliveries)
    #We add a new record in the middle of the process
    df_quarantine = pl.concat([df_quarantine, pl.DataFrame({**valid_delivery, "trip_id" : "T10","delivery_id": "D2"})])
    with pytest.raises(ValueError):
        pipeline.reconcile_deliveries(df_deliveries, df_valid_deliveries, df_quarantine)
    