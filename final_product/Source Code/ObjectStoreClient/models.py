"""Data models for S3 log parsing and metric summaries."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass(frozen=True)
class LogEntry:
    """Parsed S3 access log entry fields used for aggregation."""

    timestamp: datetime
    operation: str
    key: str
    status_code: int
    bytes_sent: int
    bytes_received: int

    @property
    def is_success(self) -> bool:
        """Return True when the HTTP status indicates success."""
        return 200 <= self.status_code < 300


@dataclass(frozen=True)
class MetricSummary:
    """Aggregated cost-driver metrics for a time window."""

    bytes_downloaded: int = 0
    bytes_uploaded: int = 0
    get_count: int = 0
    put_count: int = 0
    head_count: int = 0
    list_count: int = 0
    delete_count: int = 0

    def to_dict(self) -> dict[str, int]:
        """Convert metric summary to plain dictionary."""
        return asdict(self)

