from typing import Any
from psycopg import sql
import config

def generate_select_all(table_name:str):
    query = f"SELECT * FROM {table_name}"
    return query

def generate_select_all_where(table_name:str, condtion:str):
    query = f"""SELECT * FROM {table_name}
            WHERE {condtion}
            """
    return query
    
def generate_select_columns(table_name:str, colums:list):
    headers = ", ".join(f'{c}'for c in colums)
    query = f"SELECT {headers} FROM {table_name}"
    return query

def generate_select_random(table_name:str):
    return sql.SQL("SELECT * FROM {table} ORDER BY RANDOM() LIMIT %s").format(
        table=sql.Identifier(table_name),
        )

def generate_update_where(table_name:str, column_update:str, column_condtion:str, operator:str):
    if operator not in config.allowed_operators:
        raise ValueError(f"Operator not allowed: {operator}")
    
    return sql.SQL("UPDATE {table} SET {column_update} = %s WHERE {column_condtion}" + operator + "%s;").format(
        table=sql.Identifier(table_name),
        column_update=sql.Identifier(column_update),
        column_condtion=sql.Identifier(column_condtion),
        )

#From a list of dictionaries that contains the keys and the values of each recors, we generate a query for the new fact tables (for the split), 
# using upsert to update in the case an amount of packages from a delivery were modified.
def generate_insert_query_list_dictionaries(table_name:str, list_dictionaries:list, conflict_key:str) -> str:
    columns_header = list_dictionaries[0].keys()
    return sql.SQL("INSERT INTO {table} ({cols}) VALUES ({placeholders}) ON CONFLICT ({key}) DO UPDATE SET {upsert}").format(
                table=sql.Identifier(table_name),
                cols=sql.SQL(', ').join(sql.Identifier(c) for c in columns_header),
                placeholders=sql.SQL(', ').join(sql.Placeholder(c) for c in columns_header),
                key=sql.Identifier(conflict_key),
                upsert= sql.SQL(', ').join(sql.SQL("{upsert_col} = EXCLUDED.{upsert_col}").format(
                    upsert_col=sql.Identifier(c))
                    for c in columns_header if c != conflict_key
                )
            )

def generate_refresh_matview_query(mat_view_table:str) -> str:
    return sql.SQL("REFRESH MATERIALIZED VIEW {table}").format(
        table = sql.Identifier(mat_view_table) 
    )

def generate_count_table_rows_query(table:str) -> str:
    return sql.SQL("SELECT COUNT(*) FROM {table};").format(
        table=sql.Identifier(table)
    )