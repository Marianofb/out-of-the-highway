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
vehicle_list = ['VH-01', 'VH-02', 'VH-03', 'VH-04', 'VH-05', 'VH-06', 'VH-07', 'VH-08']
vehicle_type_list = ['Ford F-150', 'Chevrolet Silverado 1500', 'Ram 1500']
zone_list = ['ZONE-NORTE', 'ZONE-SUR', 'ZONE-ESTE', 'ZONE-OESTE', 'ZONE-CENTRO']
region_list = ['REG-AMBA', 'REG-LITORAL', 'REG-CUYO']
client_company_list = ['CLI-MELI', 'CLI-FARMA', 'CLI-RETAIL', 'CLI-FRIO']
invalid_client_company_list = ['CLI-REMI', 'CLI-YA', 'CLI-FOUR']
invalid_data_list = ['', ' ', '-', '..', '0/', 'N/A', 'null']