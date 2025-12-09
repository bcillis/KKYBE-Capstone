"""Base interface for remote storage plugin adapters."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class SegmentMetadata:
    """Metadata for a log segment."""
    topic: str
    partition: int
    base_offset: int
    size_bytes: int
    segment_id: str


class RemoteStoragePlugin(ABC):
    """
    Abstract base class for remote storage plugin adapters.
    
    This provides a common interface for testing different
    Kafka RemoteLogStorage implementations.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize plugin with configuration.
        
        Args:
            config: Plugin-specific configuration
        """
        self.config = config
        self._initialize()
    
    @abstractmethod
    def _initialize(self):
        """Initialize plugin-specific resources."""
        pass
    
    @abstractmethod
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """
        Copy a log segment to remote storage.
        
        Args:
            segment: Segment metadata
            data: Segment data
        
        Returns:
            Remote segment identifier
        """
        pass
    
    @abstractmethod
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """
        Fetch a log segment from remote storage.
        
        Args:
            segment_id: Remote segment identifier
            offset: Optional byte offset to start reading from
            length: Optional number of bytes to read
        
        Returns:
            Segment data
        """
        pass
    
    @abstractmethod
    def delete_segment(self, segment_id: str) -> bool:
        """
        Delete a log segment from remote storage.
        
        Args:
            segment_id: Remote segment identifier
        
        Returns:
            True if successful
        """
        pass
    
    @abstractmethod
    def list_segments(self, topic: str, partition: int) -> list:
        """
        List all segments for a topic-partition.
        
        Args:
            topic: Topic name
            partition: Partition number
        
        Returns:
            List of segment identifiers
        """
        pass
    
    @abstractmethod
    def get_metrics(self) -> Dict[str, Any]:
        """
        Get plugin-specific metrics.
        
        Returns:
            Dictionary of metrics
        """
        pass
    
    def close(self):
        """Clean up resources."""
        pass


class MockRemoteStoragePlugin(RemoteStoragePlugin):
    """
    Mock implementation for testing without actual remote storage.
    """
    
    def _initialize(self):
        """Initialize mock storage."""
        self._storage: Dict[str, bytes] = {}
        self._segments: Dict[str, list] = {}
        
        # Metrics
        self.copy_count = 0
        self.fetch_count = 0
        self.delete_count = 0
    
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """Copy segment to mock storage."""
        segment_id = f"{segment.topic}-{segment.partition}-{segment.base_offset}"
        self._storage[segment_id] = data
        
        key = f"{segment.topic}-{segment.partition}"
        if key not in self._segments:
            self._segments[key] = []
        self._segments[key].append(segment_id)
        
        self.copy_count += 1
        return segment_id
    
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """Fetch segment from mock storage."""
        if segment_id not in self._storage:
            raise KeyError(f"Segment {segment_id} not found")
        
        data = self._storage[segment_id]
        self.fetch_count += 1
        
        if offset is not None:
            data = data[offset:]
        if length is not None:
            data = data[:length]
        
        return data
    
    def delete_segment(self, segment_id: str) -> bool:
        """Delete segment from mock storage."""
        if segment_id in self._storage:
            del self._storage[segment_id]
            self.delete_count += 1
            return True
        return False
    
    def list_segments(self, topic: str, partition: int) -> list:
        """List segments for topic-partition."""
        key = f"{topic}-{partition}"
        return self._segments.get(key, [])
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get mock plugin metrics."""
        return {
            'copy_count': self.copy_count,
            'fetch_count': self.fetch_count,
            'delete_count': self.delete_count,
            'total_segments': len(self._storage),
            'total_bytes': sum(len(data) for data in self._storage.values())
        }
