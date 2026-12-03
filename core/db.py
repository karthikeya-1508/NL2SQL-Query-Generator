from typing import Any
from time import perf_counter
from decimal import Decimal

from sqlglot import exp, parse_one

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL

from core.config import get_settings


def get_engine(prompt_for_mysql_password: bool = True):
    settings = get_settings(prompt_for_mysql_password=prompt_for_mysql_password)
    if not settings.mysql_password:
        raise RuntimeError("MYSQL_PASSWORD is missing. Add it to .env or enter it when prompted.")

    connection_url = URL.create(
        drivername="mysql+mysqlconnector",
        username=settings.mysql_user,
        password=settings.mysql_password,
        host=settings.mysql_host,
        port=settings.mysql_port,
        database=settings.mysql_database,
    )
    return create_engine(connection_url, connect_args={"connection_timeout": 5}, pool_pre_ping=True)


def run_select_query(sql: str) -> dict[str, Any]:
    from core.validation import validate_query

    report = validate_query(sql)
    if report.status != "passed":
        raise ValueError("Unsafe or invalid SQL was blocked")
    bound_sql, parameters = parameterize_sql(report.sql)
    engine = get_engine(prompt_for_mysql_password=False)
    started = perf_counter()
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SET SESSION MAX_EXECUTION_TIME = " + str(get_settings().query_timeout_ms))
            result = connection.execute(text(bound_sql), parameters)
            rows = [dict(row._mapping) for row in result]
            columns = list(result.keys())
    finally:
        engine.dispose()
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "execution_time_ms": round((perf_counter() - started) * 1000),
    }


def parameterize_sql(sql: str) -> tuple[str, dict[str, Any]]:
    """Bind literal filter values; table and column names remain AST-validated."""
    root = parse_one(sql, read="mysql")
    parameters: dict[str, Any] = {}
    for literal in list(root.find_all(exp.Literal)):
        parent = literal.parent
        while parent is not None and not isinstance(parent, (exp.Where, exp.Having, exp.Select)):
            parent = parent.parent
        if not isinstance(parent, (exp.Where, exp.Having)):
            continue
        name = f"filter_{len(parameters)}"
        parameters[name] = literal.this if literal.is_string else Decimal(literal.this)
        literal.replace(exp.Placeholder(this=name))
    return root.sql(dialect="mysql"), parameters


def get_database_table_names() -> list[str]:
    engine = get_engine()
    inspector = inspect(engine)
    return inspector.get_table_names()


def get_database_table_schema(table_name: str) -> list[dict[str, Any]]:
    engine = get_engine()
    inspector = inspect(engine)
    return [
        {
            "name": column["name"],
            "type": str(column["type"]),
            "nullable": column["nullable"],
        }
        for column in inspector.get_columns(table_name)
    ]


def get_live_schema() -> dict[str, set[str]]:
    engine = get_engine(prompt_for_mysql_password=False)
    try:
        inspector = inspect(engine)
        return {
            table: {column["name"] for column in inspector.get_columns(table)}
            for table in inspector.get_table_names()
        }
    finally:
        engine.dispose()


def explain_select_query(sql: str) -> None:
    engine = get_engine(prompt_for_mysql_password=False)
    try:
        with engine.connect() as connection:
            connection.execute(text("EXPLAIN " + sql)).fetchall()
    finally:
        engine.dispose()

