import json
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal

import pymysql

from .policy import MAX_ROWS, TABLES, verify_grants


def verify_connection(connection):
    with connection.cursor() as cursor:
        cursor.execute("SHOW GRANTS")
        verify_grants([row[0] for row in cursor.fetchall()])
        cursor.execute("SELECT CURRENT_ROLE()")
        if cursor.fetchone()[0] != "NONE":
            raise PermissionError()
        cursor.execute("SHOW FULL TABLES")
        base = {name for name, kind in cursor.fetchall() if kind == "BASE TABLE"}
        if not set(TABLES).issubset(base):
            raise PermissionError()


def cell(value):
    if isinstance(value, (date, timedelta, Decimal)):
        value = str(value)
    if value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError("Unsupported result type")
    if isinstance(value, str) and len(value) > 2048:
        raise ValueError("Cell too large")
    return value


def read_rows(config, statement):
    with closing(pymysql.connect(**config, connect_timeout=4, read_timeout=8,
                                 write_timeout=4, autocommit=True)) as connection:
        verify_connection(connection)
        with connection.cursor() as cursor:
            cursor.execute("SET SESSION MAX_EXECUTION_TIME = 5000")
            cursor.execute("START TRANSACTION READ ONLY")
            try:
                cursor.execute(statement)
                columns = [item[0] for item in cursor.description]
                records = cursor.fetchmany(MAX_ROWS + 1)
                rows = [[cell(v) for v in row] for row in records[:MAX_ROWS]]
                result = dict(columns=columns, rows=rows, truncated=len(records) > MAX_ROWS)
                if len(json.dumps(result, allow_nan=False)) > 64000:
                    raise ValueError("Result too large")
                return result
            finally:
                connection.rollback()
