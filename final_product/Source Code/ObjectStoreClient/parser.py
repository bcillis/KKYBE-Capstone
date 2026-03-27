"""Parser for AWS S3 server access log lines."""

from __future__ import annotations

import re
import shlex
from datetime import datetime
from typing import Optional

from .models import LogEntry

_S3_TIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"

# Capture stable leading fields, then tokenize the remaining fields with shlex.
_S3_LOG_PREFIX = re.compile(
    r"^(?P<owner>\S+)\s+"
    r"(?P<bucket>\S+)\s+"
    r"\[(?P<timestamp>[^\]]+)\]\s+"
    r"(?P<remote_ip>\S+)\s+"
    r"(?P<requester>\S+)\s+"
    r"(?P<request_id>\S+)\s+"
    r"(?P<operation>\S+)\s+"
    r"(?P<key>\S+)\s+"
    r"(?P<rest>.*)$"
)


def _parse_non_negative_int(value: str) -> int:
    if value == "-":
        return 0
    parsed = int(value)
    return parsed if parsed >= 0 else 0


def parse_log_line(line: str) -> Optional[LogEntry]:
    """
    Parse one S3 server access log line.

    Returns None for malformed lines or unsupported structures.
    """

    text = line.strip()
    if not text:
        return None

    prefix_match = _S3_LOG_PREFIX.match(text)
    if prefix_match is None:
        return None

    try:
        timestamp = datetime.strptime(prefix_match.group("timestamp"), _S3_TIME_FORMAT)
        operation = prefix_match.group("operation")
        key = prefix_match.group("key")
        rest_tokens = shlex.split(prefix_match.group("rest"))
        # Expected rest: request_uri, status, error_code, bytes_sent, bytes_received, ...
        if len(rest_tokens) < 5:
            return None

        status_code = int(rest_tokens[1])
        bytes_sent = _parse_non_negative_int(rest_tokens[3])
        bytes_received = _parse_non_negative_int(rest_tokens[4])
    except (ValueError, IndexError):
        return None

    return LogEntry(
        timestamp=timestamp,
        operation=operation,
        key=key,
        status_code=status_code,
        bytes_sent=bytes_sent,
        bytes_received=bytes_received,
    )

