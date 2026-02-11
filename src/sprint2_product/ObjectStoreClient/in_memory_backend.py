"""In-memory object-store backend for local and unit testing."""

from __future__ import annotations

import io
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from .interfaces import (
    ByteRange,
    ByteStream,
    ObjectMetadata,
    ObjectNotFoundError,
    ObjectStoreClient,
    RetryableObjectStoreError,
)


@dataclass
class _FailureRule:
    remaining: int
    retryable: bool


class InMemoryObjectStoreClient(ObjectStoreClient):
    """
    Test backend with deterministic failure injection.

    Failure rules can be set per operation (optionally per key) to simulate retries.
    """

    def __init__(self) -> None:
        self._store: dict[str, bytes] = {}
        self._lock = threading.RLock()
        self._failure_rules: dict[tuple[str, Optional[str]], _FailureRule] = {}

    def fail_next(
        self,
        operation: str,
        times: int = 1,
        *,
        retryable: bool = True,
        key: Optional[str] = None,
    ) -> None:
        """Fail the next N calls for the given operation and optional key."""
        if times < 1:
            raise ValueError("times must be >= 1")
        with self._lock:
            self._failure_rules[(operation, key)] = _FailureRule(
                remaining=times,
                retryable=retryable,
            )

    def _check_failure(self, operation: str, key: Optional[str]) -> None:
        with self._lock:
            candidates = [(operation, key), (operation, None)]
            for candidate in candidates:
                rule = self._failure_rules.get(candidate)
                if rule is None:
                    continue
                if rule.remaining > 0:
                    rule.remaining -= 1
                    if rule.remaining == 0:
                        del self._failure_rules[candidate]
                    if rule.retryable:
                        raise RetryableObjectStoreError(
                            f"Injected retryable error for {operation} {key!r}"
                        )
                    raise RuntimeError(
                        f"Injected non-retryable error for {operation} {key!r}"
                    )

    def _normalize_to_bytes(self, data: ByteStream) -> bytes:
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

        chunks_from_iterable = [bytes(chunk) for chunk in data]
        return b"".join(chunks_from_iterable)

    def get(self, key: str, byte_range: Optional[ByteRange] = None) -> io.BytesIO:
        self._check_failure("get", key)
        with self._lock:
            if key not in self._store:
                raise ObjectNotFoundError(f"Object not found: {key}")
            raw = self._store[key]

        if byte_range is None:
            return io.BytesIO(raw)

        start = byte_range.start
        end = byte_range.end
        return io.BytesIO(raw[start:end])

    def put(self, key: str, data: ByteStream) -> None:
        self._check_failure("put", key)
        payload = self._normalize_to_bytes(data)
        with self._lock:
            self._store[key] = payload

    def head(self, key: str) -> ObjectMetadata:
        self._check_failure("head", key)
        with self._lock:
            if key not in self._store:
                raise ObjectNotFoundError(f"Object not found: {key}")
            size = len(self._store[key])
        return ObjectMetadata(
            key=key,
            size_bytes=size,
            etag=None,
            last_modified=datetime.now(timezone.utc),
        )

    def list(self, prefix: str) -> list[str]:
        self._check_failure("list", None)
        with self._lock:
            return sorted([k for k in self._store if k.startswith(prefix)])

    def delete(self, key: str) -> None:
        self._check_failure("delete", key)
        with self._lock:
            self._store.pop(key, None)
