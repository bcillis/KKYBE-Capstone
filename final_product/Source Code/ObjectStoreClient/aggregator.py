"""Metric aggregation for parsed S3 access log entries."""

from __future__ import annotations

from datetime import datetime

from .models import LogEntry, MetricSummary


def _in_window(entry_time: datetime, start_time: datetime, end_time: datetime) -> bool:
    return start_time <= entry_time <= end_time


def aggregate_metrics(
    entries: list[LogEntry],
    start_time: datetime,
    end_time: datetime,
) -> MetricSummary:
    """Aggregate metrics for entries that fall within [start_time, end_time]."""
    if end_time < start_time:
        raise ValueError("end_time must be greater than or equal to start_time")

    bytes_downloaded = 0
    bytes_uploaded = 0
    get_count = 0
    put_count = 0
    head_count = 0
    list_count = 0
    delete_count = 0

    for entry in entries:
        if not _in_window(entry.timestamp, start_time, end_time):
            continue

        if entry.operation == "REST.GET.OBJECT":
            get_count += 1
            if entry.is_success:
                bytes_downloaded += entry.bytes_sent
        elif entry.operation == "REST.PUT.OBJECT":
            put_count += 1
            if entry.is_success:
                bytes_uploaded += entry.bytes_received
        elif entry.operation == "REST.HEAD.OBJECT":
            head_count += 1
        elif entry.operation == "REST.GET.BUCKET":
            list_count += 1
        elif entry.operation == "REST.DELETE.OBJECT":
            delete_count += 1

    return MetricSummary(
        bytes_downloaded=bytes_downloaded,
        bytes_uploaded=bytes_uploaded,
        get_count=get_count,
        put_count=put_count,
        head_count=head_count,
        list_count=list_count,
        delete_count=delete_count,
    )

