"""Supabase Postgres storage for metric summaries using psycopg2."""

from __future__ import annotations

import os
from contextlib import contextmanager
from datetime import datetime
from typing import Generator

import psycopg2
from psycopg2.extensions import connection as PsycopgConnection

from .models import MetricSummary

_REQUIRED_ENV_VARS = (
    "SUPABASE_DB_HOST",
    "SUPABASE_DB_PORT",
    "SUPABASE_DB_NAME",
    "SUPABASE_DB_USER",
    "SUPABASE_DB_PASSWORD",
)


def _read_db_env() -> dict[str, str]:
    missing = [name for name in _REQUIRED_ENV_VARS if not os.getenv(name)]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

    return {
        "host": os.environ["SUPABASE_DB_HOST"],
        "port": os.environ["SUPABASE_DB_PORT"],
        "dbname": os.environ["SUPABASE_DB_NAME"],
        "user": os.environ["SUPABASE_DB_USER"],
        "password": os.environ["SUPABASE_DB_PASSWORD"],
        "sslmode": os.getenv("SUPABASE_DB_SSLMODE", "require"),
    }


@contextmanager
def _get_connection() -> Generator[PsycopgConnection, None, None]:
    config = _read_db_env()
    try:
        with psycopg2.connect(**config) as conn:
            yield conn
    except psycopg2.Error as exc:
        raise RuntimeError("Failed to connect to Supabase Postgres") from exc


def insert_metric_summary(
    summary: MetricSummary,
    experiment_id: str,
    start_time: datetime,
    end_time: datetime,
) -> None:
    """Insert one aggregated metric summary row into experiment_metrics table."""
    query = """
        INSERT INTO experiment_metrics (
            experiment_id,
            start_time,
            end_time,
            bytes_downloaded,
            bytes_uploaded,
            get_count,
            put_count,
            head_count,
            list_count,
            delete_count
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    params = (
        experiment_id,
        start_time,
        end_time,
        summary.bytes_downloaded,
        summary.bytes_uploaded,
        summary.get_count,
        summary.put_count,
        summary.head_count,
        summary.list_count,
        summary.delete_count,
    )

    try:
        with _get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
            conn.commit()
    except psycopg2.Error as exc:
        raise RuntimeError("Failed to insert metric summary") from exc

