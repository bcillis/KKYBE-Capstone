"""Instrumented object-store client wrapper for cost-driver metrics."""

from __future__ import annotations

import json
import random
import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from .interfaces import (
    ByteRange,
    ByteStream,
    ObjectMetadata,
    ObjectStoreClient,
    RetryableObjectStoreError,
)


_DEFAULT_COUNTERS = {
    "bytes_downloaded": 0,
    "bytes_uploaded": 0,
    "get_count": 0,
    "put_count": 0,
    "head_count": 0,
    "list_count": 0,
    "delete_count": 0,
}


class _CountingReadStream:
    """Proxy stream that increments a byte counter for bytes actually read."""

    def __init__(self, wrapped_stream: Any, on_read: Callable[[int], None]) -> None:
        self._wrapped_stream = wrapped_stream
        self._on_read = on_read

    def read(self, size: int = -1) -> bytes:
        data = self._wrapped_stream.read(size)
        self._on_read(len(data))
        return data

    def __iter__(self):
        while True:
            chunk = self.read(64 * 1024)
            if not chunk:
                break
            yield chunk

    def __enter__(self):
        if hasattr(self._wrapped_stream, "__enter__"):
            self._wrapped_stream.__enter__()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if hasattr(self._wrapped_stream, "__exit__"):
            return self._wrapped_stream.__exit__(exc_type, exc_val, exc_tb)
        if hasattr(self._wrapped_stream, "close"):
            self._wrapped_stream.close()
        return False

    def __getattr__(self, item: str) -> Any:
        return getattr(self._wrapped_stream, item)


class InstrumentedObjectStoreClient(ObjectStoreClient):
    """
    Wrapper that tracks object-store request counts and transferred bytes.

    The wrapper is transport-agnostic and can wrap SDK-backed or local clients.
    """

    def __init__(
        self,
        inner: ObjectStoreClient,
        *,
        max_retries: int = 0,
        enable_request_logging: bool = False,
        log_sample_rate: float = 1.0,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        if not 0.0 <= log_sample_rate <= 1.0:
            raise ValueError("log_sample_rate must be in [0.0, 1.0]")

        self._inner = inner
        self._max_retries = max_retries
        self._enable_request_logging = enable_request_logging
        self._log_sample_rate = log_sample_rate
        self._lock = threading.RLock()
        self._counters = dict(_DEFAULT_COUNTERS)
        self._request_logs: list[dict[str, Any]] = []
        self._run_id = 1
        self._run_started_at = datetime.now(timezone.utc)

    @property
    def request_logs(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._request_logs)

    def reset_counters(self) -> None:
        """Reset counters and request logs for a fresh run."""
        with self._lock:
            self._counters = dict(_DEFAULT_COUNTERS)
            self._request_logs = []
            self._run_id += 1
            self._run_started_at = datetime.now(timezone.utc)

    def get_counters(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counters)

    def get_run_summary(self) -> dict[str, Any]:
        with self._lock:
            return {
                "run_id": self._run_id,
                "run_started_at": self._run_started_at.isoformat(),
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "metrics": dict(self._counters),
                "request_logs_emitted": len(self._request_logs),
                "request_logging_enabled": self._enable_request_logging,
                "log_sample_rate": self._log_sample_rate,
            }

    def get_run_summary_json(self) -> str:
        return json.dumps(self.get_run_summary(), indent=2, sort_keys=True)

    def _increment(self, metric_name: str, by: int = 1) -> None:
        with self._lock:
            self._counters[metric_name] += by

    def _should_log(self) -> bool:
        return self._enable_request_logging and random.random() <= self._log_sample_rate

    def _record_log(
        self,
        operation: str,
        key_or_prefix: str,
        status: str,
        latency_ms: float,
        exception_text: Optional[str],
    ) -> None:
        if not self._should_log():
            return
        entry = {
            "operation": operation,
            "key_or_prefix": key_or_prefix[:128],
            "status": status,
            "exception": exception_text,
            "latency_ms": round(latency_ms, 3),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            self._request_logs.append(entry)

    def _is_retryable(self, exc: Exception) -> bool:
        return isinstance(exc, RetryableObjectStoreError)

    def _materialize_upload(self, data: ByteStream) -> bytes:
        if isinstance(data, (bytes, bytearray, memoryview)):
            return bytes(data)
        if hasattr(data, "read"):
            chunks: list[bytes] = []
            while True:
                chunk = data.read(64 * 1024)
                if not chunk:
                    break
                chunks.append(chunk)
            return b"".join(chunks)
        return b"".join(bytes(chunk) for chunk in data)

    def get(self, key: str, byte_range: Optional[ByteRange] = None) -> _CountingReadStream:
        attempt = 0
        while True:
            attempt += 1
            self._increment("get_count", 1)
            started = time.perf_counter()
            try:
                stream = self._inner.get(key, byte_range=byte_range)
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("get", key, "success", latency, None)
                return _CountingReadStream(
                    stream,
                    lambda count: self._increment("bytes_downloaded", count),
                )
            except Exception as exc:
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("get", key, "error", latency, str(exc))
                if self._is_retryable(exc) and attempt <= self._max_retries:
                    continue
                raise

    def put(self, key: str, data: ByteStream) -> None:
        payload = self._materialize_upload(data)
        attempt = 0
        while True:
            attempt += 1
            self._increment("put_count", 1)
            started = time.perf_counter()
            try:
                self._inner.put(key, payload)
                latency = (time.perf_counter() - started) * 1000.0
                self._increment("bytes_uploaded", len(payload))
                self._record_log("put", key, "success", latency, None)
                return
            except Exception as exc:
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("put", key, "error", latency, str(exc))
                if self._is_retryable(exc) and attempt <= self._max_retries:
                    continue
                raise

    def head(self, key: str) -> ObjectMetadata:
        attempt = 0
        while True:
            attempt += 1
            self._increment("head_count", 1)
            started = time.perf_counter()
            try:
                metadata = self._inner.head(key)
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("head", key, "success", latency, None)
                return metadata
            except Exception as exc:
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("head", key, "error", latency, str(exc))
                if self._is_retryable(exc) and attempt <= self._max_retries:
                    continue
                raise

    def list(self, prefix: str) -> list[str]:
        attempt = 0
        while True:
            attempt += 1
            self._increment("list_count", 1)
            started = time.perf_counter()
            try:
                result = self._inner.list(prefix)
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("list", prefix, "success", latency, None)
                return result
            except Exception as exc:
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("list", prefix, "error", latency, str(exc))
                if self._is_retryable(exc) and attempt <= self._max_retries:
                    continue
                raise

    def delete(self, key: str) -> None:
        attempt = 0
        while True:
            attempt += 1
            self._increment("delete_count", 1)
            started = time.perf_counter()
            try:
                self._inner.delete(key)
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("delete", key, "success", latency, None)
                return
            except Exception as exc:
                latency = (time.perf_counter() - started) * 1000.0
                self._record_log("delete", key, "error", latency, str(exc))
                if self._is_retryable(exc) and attempt <= self._max_retries:
                    continue
                raise
