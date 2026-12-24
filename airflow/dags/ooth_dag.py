import pendulum
from datetime import timedelta

from airflow.sdk import dag, task

@dag(
    dag_id="ooth_dag",
    start_date=pendulum.datetime(2026, 10, 16, tz='America/Argentina/Buenos_Aires'), 
    schedule="0 8 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries":2,
        "retry_delay":timedelta(minutes=2)
    }
) 
def ooth_dag():
    @task
    def seed_database_client():
        import config, seed_deliveries
        seed_deliveries.add_new_records(10, 10, config.conflict_key_deliveries, False)
        #Uploading new records with errors
        seed_deliveries.add_new_records(2, 5, config.conflict_key_deliveries, True)

    @task
    def update_records_from_clietns_database():
        import config, seed_deliveries
        seed_deliveries.update_random_deliveries_packages_amount(10, config.conflict_key_deliveries)

    @task
    def etl():
        import config, pipeline
        pipeline.split_deliveries_write_and_refresh(config.conflict_key_deliveries)

    seed_database_client() >> update_records_from_clietns_database() >> etl()

ooth_dag()