import polars as pl
import pandera.polars as pa
import config

def assigned_packages_equal_sum_all(data: pa.PolarsData) -> pl.LazyFrame:
    return data.lazyframe.select(
        pl.col("packages_assigned") == (pl.col("packages_delivered") + pl.col("packages_returned") + pl.col("packages_damaged"))
    )

check_no_invalid_data = pa.Check.notin(config.invalid_data_list)
check_is_in_depot_list = pa.Check.isin(config.depot_list)
check_is_in_client_comapny_list = pa.Check.isin(config.client_company_list)
check_is_in_driver_list = pa.Check.isin(config.driver_list)
check_is_in_region_list = pa.Check.isin(config.region_list)
check_is_in_vehicle_list = pa.Check.isin(config.vehicle_list)
check_is_in_vehicle_type_list = pa.Check.isin(config.vehicle_type_list)
check_is_in_zone_list = pa.Check.isin(config.zone_list)
check_total_packages = pa.Check(assigned_packages_equal_sum_all, name="assigned_packages_equal_sum_all")

def schema_deliveries_df() -> pa.DataFrameSchema:
    schema = pa.DataFrameSchema(
            {
            "delivery_id": pa.Column(
                dtype=str, 
                nullable=False,
                unique=True,
                required=True,
                checks=[check_no_invalid_data],
            ),
            "trip_date": pa.Column(
                dtype=pl.Date,
                nullable=False,
            ),
            "departure_time": pa.Column(
                dtype=pl.Time, 
                nullable=False,          
            ),        
            "arrival_datetime_real": pa.Column(
                dtype=pl.Datetime,
                nullable=False,               
            ),
            "arrival_datetime_eta": pa.Column(
                dtype=pl.Datetime,       
                nullable=False,           
            ),
            "depot_id": pa.Column(
                dtype=str,        
                nullable=False,
                checks=[check_is_in_depot_list]      
            ),
            "zone_id": pa.Column(
                dtype=str,        
                nullable=False,
                checks=[check_is_in_zone_list],
            ),
            "region_id": pa.Column(
                dtype=str,        
                nullable=False,
                checks=[check_is_in_region_list],  
            ),
            "client_company_id": pa.Column(
                dtype=str,      
                nullable=False,
                checks=[check_is_in_client_comapny_list],          
            ),
            "driver_id": pa.Column(
                dtype=str,   
                nullable=False,
                checks=[check_is_in_driver_list],                     
            ),
            "vehicle_id": pa.Column(
                dtype=str,    
                nullable=False,            
                checks=[check_is_in_vehicle_list],          
            ),
            "vehicle_type": pa.Column(
                dtype=str,      
                nullable=False,        
                checks=[check_is_in_vehicle_type_list],          
            ),
            "packages_assigned": pa.Column(
                dtype=pl.Int64,     
                nullable=False,       
                checks=pa.Check.ge(1),
            ),
            "packages_delivered": pa.Column(
                dtype=pl.Int64,     
                nullable=False,           
                checks=pa.Check.ge(1)
            ),
            "packages_returned": pa.Column(
                dtype=pl.Int64,      
                nullable=False,        
                checks=pa.Check.ge(1),
            ),
            "packages_damaged": pa.Column(
                dtype=pl.Int64,      
                nullable=False,       
                checks=pa.Check.ge(1),
            ),
            "delivery_attempts": pa.Column(
                dtype=pl.Int64,      
                nullable=False,   
                checks=pa.Check.ge(1),
            ),
            "km_realized": pa.Column(
                dtype=pl.Float64,      
                nullable=False,     
                checks=pa.Check.ge(1),
            ),
            "km_planned": pa.Column(
                dtype=pl.Float64,      
                nullable=False,
                checks=pa.Check.ge(1),   
            ),
            "fuel_liters": pa.Column(
                dtype=pl.Float64,    
                nullable=False,     
                checks=pa.Check.ge(1),
            ),
            "trip_cost": pa.Column(
                dtype=pl.Float64,      
                nullable=False,
                checks=pa.Check.ge(1),
            ),
            "weight_kg": pa.Column(
                dtype=pl.Float64,       
                nullable=False,
                checks=pa.Check.ge(1),
            ),
            "volume_load": pa.Column(
                dtype=pl.Float64,      
                nullable=False,
                checks=pa.Check.ge(1),
            ),
            "temp_min_c": pa.Column(
                dtype=pl.Float64,     
                nullable=False,
            ),
            "temp_max_c": pa.Column(
                dtype=pl.Float64,        
                nullable=False,
            ),
            "trip_id": pa.Column(
                dtype=str, 
                nullable=False,
                required=True,
                checks=[check_no_invalid_data]
            ),
            "created_at": pa.Column(
                dtype=pl.Datetime(time_zone="UTC"),   
                nullable=False,               
            ),
            "updated_at": pa.Column(
                dtype=pl.Datetime(time_zone="UTC"),   
                nullable=False,          
            ),                                                                                                                                                                                                            
        },
        checks=[check_total_packages],
        drop_invalid_rows=True
        )   

    return schema