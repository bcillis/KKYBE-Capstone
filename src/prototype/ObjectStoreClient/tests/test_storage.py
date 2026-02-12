"""Unit tests for Supabase Postgres storage."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from prototype.ObjectStoreClient.models import MetricSummary
from prototype.ObjectStoreClient.storage import insert_metric_summary


class _FakeCursor:
    def __init__(self, state: dict[str, object]) -> None:
        self._state = state

    def __enter__(self) -> "_FakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False

    def execute(self, query: str, params: tuple[object, ...]) -> None:
        self._state["query"] = query
        self._state["params"] = params


class _FakeConnection:
    def __init__(self, state: dict[str, object]) -> None:
        self._state = state

    def __enter__(self) -> "_FakeConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self._state)

    def commit(self) -> None:
        self._state["committed"] = True


def test_insert_metric_summary_executes_expected_sql(monkeypatch: pytest.MonkeyPatch) -> None:
    for env_name, value in {
        "SUPABASE_DB_HOST": "localhost",
        "SUPABASE_DB_PORT": "5432",
        "SUPABASE_DB_NAME": "postgres",
        "SUPABASE_DB_USER": "postgres",
        "SUPABASE_DB_PASSWORD": "pw",
    }.items():
        monkeypatch.setenv(env_name, value)

    state: dict[str, object] = {}

    def fake_connect(**kwargs):  # type: ignore[no-untyped-def]
        state["connect_kwargs"] = kwargs
        return _FakeConnection(state)

    monkeypatch.setattr("prototype.ObjectStoreClient.storage.psycopg2.connect", fake_connect)

    summary = MetricSummary(
        bytes_downloaded=10,
        bytes_uploaded=20,
        get_count=1,
        put_count=2,
        head_count=3,
        list_count=4,
        delete_count=5,
    )
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)

    insert_metric_summary(summary, "exp-001", start, end)

    assert "INSERT INTO experiment_metrics" in str(state["query"])
    assert state["params"] == (
        "exp-001",
        start,
        end,
        10,
        20,
        1,
        2,
        3,
        4,
        5,
    )
    assert state["connect_kwargs"] == {
        "host": "localhost",
        "port": "5432",
        "dbname": "postgres",
        "user": "postgres",
        "password": "pw",
        "sslmode": "require",
    }
    assert state["committed"] is True


def test_missing_env_variables_raise_error(monkeypatch: pytest.MonkeyPatch) -> None:
    for env_name in (
        "SUPABASE_DB_HOST",
        "SUPABASE_DB_PORT",
        "SUPABASE_DB_NAME",
        "SUPABASE_DB_USER",
        "SUPABASE_DB_PASSWORD",
    ):
        monkeypatch.delenv(env_name, raising=False)

    summary = MetricSummary()
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="Missing required environment variables"):
        insert_metric_summary(summary, "exp-002", start, end)

