from pathlib import Path
import re

import mysql.connector
import pandas as pd
from mysql.connector import Error
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from core.config import get_settings


DATASET_FOLDER = Path(__file__).resolve().parent / "Hospital_Management"


def normalize_name(name: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", name.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if cleaned and cleaned[0].isdigit():
        cleaned = f"col_{cleaned}"
    return cleaned or "unnamed_column"


def create_database() -> None:
    settings = get_settings(prompt_for_mysql_password=True)
    try:
        connection = mysql.connector.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
        )
        cursor = connection.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{settings.mysql_database}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cursor.close()
        connection.close()
        print(f"Database ready: {settings.mysql_database}")
    except Error as exc:
        raise RuntimeError(
            "MySQL connection failed. Check MYSQL_HOST, MYSQL_PORT, MYSQL_USER, and MYSQL_PASSWORD."
        ) from exc


def build_engine():
    settings = get_settings(prompt_for_mysql_password=True)
    if not settings.mysql_password:
        raise RuntimeError("MYSQL_PASSWORD is missing.")

    connection_url = URL.create(
        drivername="mysql+mysqlconnector",
        username=settings.mysql_user,
        password=settings.mysql_password,
        host=settings.mysql_host,
        port=settings.mysql_port,
        database=settings.mysql_database,
    )
    return create_engine(connection_url)


def import_csv_files() -> None:
    if not DATASET_FOLDER.exists():
        raise FileNotFoundError(f"Dataset folder not found: {DATASET_FOLDER}")

    csv_files = sorted(DATASET_FOLDER.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in: {DATASET_FOLDER}")

    engine = build_engine()
    for csv_file in csv_files:
        table_name = normalize_name(csv_file.stem)
        dataframe = pd.read_csv(csv_file)
        dataframe.columns = [normalize_name(column) for column in dataframe.columns]

        dataframe.to_sql(
            name=table_name,
            con=engine,
            if_exists="replace",
            index=False,
        )
        print(f"Imported {csv_file.name} -> {table_name}")


if __name__ == "__main__":
    create_database()
    import_csv_files()

