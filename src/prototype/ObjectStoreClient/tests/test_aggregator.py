"""Unit tests for metrics aggregation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from prototype.ObjectStoreClient.aggregator import aggregate_metrics
from prototype.ObjectStoreClient.models import LogEntry


def _entry(
    *,
    seconds: int,
    operation: str,
    status_code: int,
    bytes_sent: int = 0,
    bytes_received: int = 0,
) -> LogEntry:
    base = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    return LogEntry(
        timestamp=base + timedelta(seconds=seconds),
        operation=operation,
        key="k",
        status_code=status_code,
        bytes_sent=bytes_sent,
        bytes_received=bytes_received,
    )


def test_correct_byte_totals() -> None:
    entries = [
        _entry(seconds=0, operation="REST.GET.OBJECT", status_code=200, bytes_sent=100),
        _entry(seconds=1, operation="REST.GET.OBJECT", status_code=500, bytes_sent=999),
        _entry(
            seconds=2,
            operation="REST.PUT.OBJECT",
            status_code=200,
            bytes_received=400,
        ),
        _entry(
            seconds=3,
            operation="REST.PUT.OBJECT",
            status_code=503,
            bytes_received=700,
        ),
    ]
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)

    summary = aggregate_metrics(entries, start, end)
    assert summary.bytes_downloaded == 100
    assert summary.bytes_uploaded == 400


def test_correct_operation_counts() -> None:
    entries = [
        _entry(seconds=0, operation="REST.GET.OBJECT", status_code=200),
        _entry(seconds=1, operation="REST.PUT.OBJECT", status_code=200),
        _entry(seconds=2, operation="REST.HEAD.OBJECT", status_code=200),
        _entry(seconds=3, operation="REST.GET.BUCKET", status_code=200),
        _entry(seconds=4, operation="REST.DELETE.OBJECT", status_code=204),
    ]
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)
    summary = aggregate_metrics(entries, start, end)
    assert summary.get_count == 1
    assert summary.put_count == 1
    assert summary.head_count == 1
    assert summary.list_count == 1
    assert summary.delete_count == 1


def test_retry_counting() -> None:
    entries = [
        _entry(seconds=0, operation="REST.GET.OBJECT", status_code=503, bytes_sent=0),
        _entry(seconds=1, operation="REST.GET.OBJECT", status_code=200, bytes_sent=80),
    ]
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)
    summary = aggregate_metrics(entries, start, end)
    assert summary.get_count == 2
    assert summary.bytes_downloaded == 80


def test_time_window_filtering() -> None:
    entries = [
        _entry(seconds=-5, operation="REST.GET.OBJECT", status_code=200, bytes_sent=100),
        _entry(seconds=0, operation="REST.GET.OBJECT", status_code=200, bytes_sent=50),
        _entry(seconds=61, operation="REST.GET.OBJECT", status_code=200, bytes_sent=25),
    ]
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)
    summary = aggregate_metrics(entries, start, end)
    assert summary.get_count == 1
    assert summary.bytes_downloaded == 50


def test_mixed_operations() -> None:
    entries = [
        _entry(seconds=0, operation="REST.GET.OBJECT", status_code=200, bytes_sent=11),
        _entry(
            seconds=1,
            operation="REST.PUT.OBJECT",
            status_code=200,
            bytes_received=13,
        ),
        _entry(seconds=2, operation="REST.HEAD.OBJECT", status_code=200),
        _entry(seconds=3, operation="REST.GET.BUCKET", status_code=200),
        _entry(seconds=4, operation="REST.DELETE.OBJECT", status_code=204),
    ]
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)
    summary = aggregate_metrics(entries, start, end)
    assert summary.bytes_downloaded == 11
    assert summary.bytes_uploaded == 13
    assert summary.get_count == 1
    assert summary.put_count == 1
    assert summary.head_count == 1
    assert summary.list_count == 1
    assert summary.delete_count == 1


def test_empty_input() -> None:
    start = datetime(2026, 2, 10, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 2, 10, 12, 1, 0, tzinfo=timezone.utc)
    summary = aggregate_metrics([], start, end)
    assert summary.bytes_downloaded == 0
    assert summary.bytes_uploaded == 0
    assert summary.get_count == 0
    assert summary.put_count == 0
    assert summary.head_count == 0
    assert summary.list_count == 0
    assert summary.delete_count == 0

