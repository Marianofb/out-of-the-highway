#database.py
import os
import psycopg

def get_connection(db_url_env:str):
    return psycopg.connect(os.environ[db_url_env])

def execute(db_url_env:str, query:str, params:tuple = None):
    with get_connection(db_url_env) as conn:
        with conn.cursor() as curs:
            curs.execute(query, params)
        return conn.commit()

def executemany(db_url_env:str, query:str, list:list):
    with get_connection(db_url_env) as conn:
        with conn.cursor() as curs:
            curs.executemany(query, list)
        return conn.commit()

def is_table_empty(db_url_env:str, table_name:str) -> bool:
    with get_connection(db_url_env) as conn:
            with conn.cursor() as curs:
                curs.execute(f"SELECT COUNT(*) FROM {table_name};")
                if curs.fetchone()[0] == 0:
                    return True
                else:
                    return False