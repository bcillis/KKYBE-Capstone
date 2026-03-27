"""Unit tests for S3 log source helpers."""

from __future__ import annotations

from typing import Iterator

import botocore.exceptions
import pytest

from prototype.ObjectStoreClient.s3_source import iter_s3_log_lines


class _FakeStreamingBody:
    def __init__(self, lines: list[bytes]) -> None:
        self._lines = lines
        self.closed = False

    def iter_lines(self) -> Iterator[bytes]:
        for line in self._lines:
            yield line

    def close(self) -> None:
        self.closed = True


class _FakePaginator:
    def __init__(self, pages: list[dict[str, object]]) -> None:
        self._pages = pages

    def paginate(self, **kwargs):  # type: ignore[no-untyped-def]
        return self._pages


class _FakeS3Client:
    def __init__(self) -> None:
        self._bodies: dict[str, _FakeStreamingBody] = {
            "logs/a.log": _FakeStreamingBody([b"line-a1", b"line-a2"]),
            "logs/b.log": _FakeStreamingBody([b"line-b1"]),
        }

    def get_paginator(self, name: str) -> _FakePaginator:
        assert name == "list_objects_v2"
        return _FakePaginator(
            [
                {"Contents": [{"Key": "logs/a.log"}, {"Key": "logs/b.log"}]},
            ]
        )

    def get_object(self, *, Bucket: str, Key: str):  # type: ignore[no-untyped-def]
        assert Bucket == "my-log-bucket"
        return {"Body": self._bodies[Key]}


def test_iter_s3_log_lines_reads_all_lines() -> None:
    client = _FakeS3Client()
    lines = list(iter_s3_log_lines(client, bucket="my-log-bucket", prefix="logs/"))
    assert lines == ["line-a1", "line-a2", "line-b1"]


def test_iter_s3_log_lines_wraps_boto_errors() -> None:
    class _ErrorClient:
        def get_paginator(self, name: str):  # type: ignore[no-untyped-def]
            raise botocore.exceptions.BotoCoreError()

    with pytest.raises(RuntimeError, match="Failed to read log objects"):
        list(iter_s3_log_lines(_ErrorClient(), bucket="my-log-bucket", prefix="logs/"))

