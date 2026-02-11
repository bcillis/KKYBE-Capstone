"""Core interfaces for object-store clients."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import BinaryIO, Iterable, Optional, Protocol, Union


ByteStream = Union[bytes, bytearray, memoryview, BinaryIO, Iterable[bytes]]


class ReadableBody(Protocol):
    """Minimal protocol required for streamed download bodies."""

    def read(self, size: int = -1) -> bytes:
        """Read up to size bytes from the body."""


@dataclass(frozen=True)
class ByteRange:
    """
    Byte range for GET requests.

    start is inclusive. end is exclusive (Python slicing semantics).
    """

    start: int
    end: Optional[int] = None

    def __post_init__(self) -> None:
        if self.start < 0:
            raise ValueError("start must be >= 0")
        if self.end is not None and self.end < self.start:
            raise ValueError("end must be >= start")


@dataclass(frozen=True)
class ObjectMetadata:
    """Metadata returned by HEAD requests."""

    key: str
    size_bytes: int
    etag: Optional[str] = None
    last_modified: Optional[datetime] = None


class ObjectStoreError(Exception):
    """Base exception for object-store operations."""


class ObjectNotFoundError(ObjectStoreError):
    """Raised when an object key cannot be found."""


class RetryableObjectStoreError(ObjectStoreError):
    """Raised for transient failures that can be retried."""


class ObjectStoreClient(ABC):
    """Interface for object-store operations to be wrapped/instrumented."""

    @abstractmethod
    def get(self, key: str, byte_range: Optional[ByteRange] = None) -> ReadableBody:
        """Get object content as a readable byte stream."""

    @abstractmethod
    def put(self, key: str, data: ByteStream) -> None:
        """Put object content from bytes or a byte stream."""

    @abstractmethod
    def head(self, key: str) -> ObjectMetadata:
        """Get object metadata."""

    @abstractmethod
    def list(self, prefix: str) -> list[str]:
        """List object keys under a prefix."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete an object key."""
