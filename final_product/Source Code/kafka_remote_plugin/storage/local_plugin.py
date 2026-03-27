"""
Local file-based remote storage plugin for testing.

This plugin simulates remote storage using the local filesystem,
making it easy to test without cloud dependencies.
"""

import os
import time
import json
from typing import Dict, Any, Optional, List
from pathlib import Path

from kafka_remote_tester.plugins.base import RemoteStoragePlugin, SegmentMetadata


class LocalFileRemoteStoragePlugin(RemoteStoragePlugin):
    """
    Local file-based implementation of remote storage.
    
    This is useful for:
    - Testing without cloud costs
    - Development and debugging
    - CI/CD pipelines
    - Benchmarking pure I/O performance
    """
    
    def _initialize(self):
        """Initialize local storage directory."""
        self.base_path = Path(self.config.get('base_path', '/tmp/kafka_remote_storage'))
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Create metadata directory
        self.metadata_path = self.base_path / 'metadata'
        self.metadata_path.mkdir(exist_ok=True)
        
        # Metrics
        self.bytes_written = 0
        self.bytes_read = 0
        self.copy_latencies = []
        self.fetch_latencies = []
        self.delete_count = 0
    
    def _get_segment_path(self, segment_id: str) -> Path:
        """Get the file path for a segment."""
        return self.base_path / f"{segment_id}.seg"
    
    def _get_metadata_path(self, segment_id: str) -> Path:
        """Get the metadata file path for a segment."""
        return self.metadata_path / f"{segment_id}.meta.json"
    
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """Copy segment to local storage."""
        start_time = time.time()
        
        segment_id = f"{segment.topic}-p{segment.partition}-{segment.base_offset}"
        segment_path = self._get_segment_path(segment_id)
        metadata_path = self._get_metadata_path(segment_id)
        
        # Write segment data
        with open(segment_path, 'wb') as f:
            f.write(data)
        
        # Write metadata
        metadata = {
            'topic': segment.topic,
            'partition': segment.partition,
            'base_offset': segment.base_offset,
            'size_bytes': segment.size_bytes,
            'timestamp': time.time()
        }
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f)
        
        # Update metrics
        self.bytes_written += len(data)
        latency_ms = (time.time() - start_time) * 1000
        self.copy_latencies.append(latency_ms)
        
        return segment_id
    
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """Fetch segment from local storage."""
        start_time = time.time()
        
        segment_path = self._get_segment_path(segment_id)
        
        if not segment_path.exists():
            raise FileNotFoundError(f"Segment {segment_id} not found")
        
        # Read segment data
        with open(segment_path, 'rb') as f:
            if offset is not None:
                f.seek(offset)
            
            if length is not None:
                data = f.read(length)
            else:
                data = f.read()
        
        # Update metrics
        self.bytes_read += len(data)
        latency_ms = (time.time() - start_time) * 1000
        self.fetch_latencies.append(latency_ms)
        
        return data
    
    def delete_segment(self, segment_id: str) -> bool:
        """Delete segment from local storage."""
        segment_path = self._get_segment_path(segment_id)
        metadata_path = self._get_metadata_path(segment_id)
        
        deleted = False
        
        if segment_path.exists():
            segment_path.unlink()
            deleted = True
        
        if metadata_path.exists():
            metadata_path.unlink()
        
        if deleted:
            self.delete_count += 1
        
        return deleted
    
    def list_segments(self, topic: str, partition: int) -> List[str]:
        """List all segments for a topic-partition."""
        prefix = f"{topic}-p{partition}-"
        segments = []
        
        for file_path in self.base_path.glob(f"{prefix}*.seg"):
            segment_id = file_path.stem
            segments.append(segment_id)
        
        return sorted(segments)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get plugin-specific metrics."""
        avg_copy_latency = sum(self.copy_latencies) / len(self.copy_latencies) if self.copy_latencies else 0
        avg_fetch_latency = sum(self.fetch_latencies) / len(self.fetch_latencies) if self.fetch_latencies else 0
        
        # Count total segments
        total_segments = len(list(self.base_path.glob("*.seg")))
        
        # Calculate total storage size
        total_storage_bytes = sum(f.stat().st_size for f in self.base_path.glob("*.seg"))
        
        return {
            'plugin_type': 'local_file',
            'base_path': str(self.base_path),
            'bytes_written': self.bytes_written,
            'bytes_read': self.bytes_read,
            'total_segments': total_segments,
            'total_storage_bytes': total_storage_bytes,
            'copy_operations': len(self.copy_latencies),
            'fetch_operations': len(self.fetch_latencies),
            'delete_operations': self.delete_count,
            'avg_copy_latency_ms': avg_copy_latency,
            'avg_fetch_latency_ms': avg_fetch_latency
        }
    
    def close(self):
        """Clean up resources."""
        # Optionally clean up temp files
        pass
