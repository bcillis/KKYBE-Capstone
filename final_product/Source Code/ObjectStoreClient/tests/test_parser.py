"""Unit tests for S3 access log parsing."""

from __future__ import annotations

from prototype.ObjectStoreClient.parser import parse_log_line


def _line(
    *,
    timestamp: str,
    operation: str,
    key: str,
    status: int,
    bytes_sent: int,
    bytes_received: int,
    request_uri: str = "GET /my-bucket/path HTTP/1.1",
) -> str:
    return (
        "79a59df900b949e55d96a1e698fba123 my-bucket "
        f"[{timestamp}] 192.0.2.10 arn:aws:iam::111122223333:user/alice "
        f"3E57427F33A7A5C7 {operation} {key} "
        f"\"{request_uri}\" {status} - {bytes_sent} {bytes_received} "
        "10 9 \"-\" \"agent\" - host SigV4 Cipher AuthHeader "
        "my-bucket.s3.amazonaws.com TLSv1.2"
    )


def test_parse_valid_get() -> None:
    entry = parse_log_line(
        _line(
            timestamp="10/Feb/2026:12:00:00 +0000",
            operation="REST.GET.OBJECT",
            key="obj-a",
            status=200,
            bytes_sent=1024,
            bytes_received=0,
        )
    )
    assert entry is not None
    assert entry.operation == "REST.GET.OBJECT"
    assert entry.status_code == 200
    assert entry.bytes_sent == 1024


def test_parse_valid_put() -> None:
    entry = parse_log_line(
        _line(
            timestamp="10/Feb/2026:12:00:01 +0000",
            operation="REST.PUT.OBJECT",
            key="obj-b",
            status=200,
            bytes_sent=0,
            bytes_received=4096,
            request_uri="PUT /my-bucket/obj-b HTTP/1.1",
        )
    )
    assert entry is not None
    assert entry.operation == "REST.PUT.OBJECT"
    assert entry.bytes_received == 4096


def test_parse_failed_put() -> None:
    entry = parse_log_line(
        _line(
            timestamp="10/Feb/2026:12:00:02 +0000",
            operation="REST.PUT.OBJECT",
            key="obj-c",
            status=500,
            bytes_sent=0,
            bytes_received=8192,
            request_uri="PUT /my-bucket/obj-c HTTP/1.1",
        )
    )
    assert entry is not None
    assert entry.status_code == 500


def test_parse_malformed_line() -> None:
    assert parse_log_line("this is not a valid s3 server access log line") is None


def test_parse_range_get() -> None:
    entry = parse_log_line(
        _line(
            timestamp="10/Feb/2026:12:00:03 +0000",
            operation="REST.GET.OBJECT",
            key="obj-d",
            status=206,
            bytes_sent=512,
            bytes_received=0,
            request_uri="GET /my-bucket/obj-d HTTP/1.1",
        )
    )
    assert entry is not None
    assert entry.status_code == 206
    assert entry.bytes_sent == 512


def test_parse_zero_byte_get() -> None:
    entry = parse_log_line(
        _line(
            timestamp="10/Feb/2026:12:00:04 +0000",
            operation="REST.GET.OBJECT",
            key="obj-e",
            status=200,
            bytes_sent=0,
            bytes_received=0,
        )
    )
    assert entry is not None
    assert entry.bytes_sent == 0

