"""
Azure Blob Storage based remote storage plugin.

Compatible with LinkedIn's kafka-remote-storage-azure approach.
"""

import time
from typing import Dict, Any, Optional, List
from azure.storage.blob import BlobServiceClient, BlobClient
from azure.core.exceptions import ResourceNotFoundError

from kafka_remote_tester.plugins.base import RemoteStoragePlugin, SegmentMetadata


class AzureRemoteStoragePlugin(RemoteStoragePlugin):
    """
    Azure Blob Storage implementation of Kafka remote storage.
    
    This implementation mirrors the approach used by LinkedIn's
    kafka-remote-storage-azure plugin.
    """
    
    def _initialize(self):
        """Initialize Azure Blob Storage client."""
        connection_string = self.config.get('connection_string')
        account_url = self.config.get('account_url')
        container_name = self.config.get('container_name', 'kafka-remote-storage')
        
        if connection_string:
            self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)
        elif account_url:
            self.blob_service_client = BlobServiceClient(account_url=account_url)
        else:
            raise ValueError("Must provide either connection_string or account_url")
        
        self.container_name = container_name
        self.container_client = self.blob_service_client.get_container_client(container_name)
        
        # Create container if it doesn't exist
        try:
            self.container_client.create_container()
        except Exception:
            pass  # Container already exists
        
        # Metrics
        self.bytes_written = 0
        self.bytes_read = 0
        self.copy_count = 0
        self.fetch_count = 0
        self.delete_count = 0
        self.copy_latencies = []
        self.fetch_latencies = []
    
    def _get_blob_name(self, segment_id: str) -> str:
        """Get blob name for segment."""
        # Use hierarchical structure: topic/partition/offset
        parts = segment_id.split('-')
        if len(parts) >= 3:
            topic = parts[0]
            partition = parts[1].replace('p', '')
            offset = parts[2]
            return f"{topic}/partition-{partition}/{offset}.segment"
        return f"segments/{segment_id}.segment"
    
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """Upload segment to Azure Blob Storage."""
        start_time = time.time()
        
        segment_id = f"{segment.topic}-p{segment.partition}-{segment.base_offset}"
        blob_name = self._get_blob_name(segment_id)
        
        # Get blob client
        blob_client = self.container_client.get_blob_client(blob_name)
        
        # Upload with metadata
        metadata = {
            'topic': segment.topic,
            'partition': str(segment.partition),
            'base_offset': str(segment.base_offset),
            'size_bytes': str(segment.size_bytes)
        }
        
        blob_client.upload_blob(data, overwrite=True, metadata=metadata)
        
        # Update metrics
        self.bytes_written += len(data)
        self.copy_count += 1
        latency_ms = (time.time() - start_time) * 1000
        self.copy_latencies.append(latency_ms)
        
        return segment_id
    
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """Download segment from Azure Blob Storage."""
        start_time = time.time()
        
        blob_name = self._get_blob_name(segment_id)
        blob_client = self.container_client.get_blob_client(blob_name)
        
        try:
            # Download with optional range
            if offset is not None or length is not None:
                download_offset = offset or 0
                download_length = length or None
                downloader = blob_client.download_blob(offset=download_offset, length=download_length)
            else:
                downloader = blob_client.download_blob()
            
            data = downloader.readall()
            
            # Update metrics
            self.bytes_read += len(data)
            self.fetch_count += 1
            latency_ms = (time.time() - start_time) * 1000
            self.fetch_latencies.append(latency_ms)
            
            return data
            
        except ResourceNotFoundError:
            raise FileNotFoundError(f"Segment {segment_id} not found in Azure Blob Storage")
    
    def delete_segment(self, segment_id: str) -> bool:
        """Delete segment from Azure Blob Storage."""
        blob_name = self._get_blob_name(segment_id)
        blob_client = self.container_client.get_blob_client(blob_name)
        
        try:
            blob_client.delete_blob()
            self.delete_count += 1
            return True
        except ResourceNotFoundError:
            return False
    
    def list_segments(self, topic: str, partition: int) -> List[str]:
        """List all segments for a topic-partition."""
        prefix = f"{topic}/partition-{partition}/"
        segments = []
        
        blob_list = self.container_client.list_blobs(name_starts_with=prefix)
        
        for blob in blob_list:
            # Extract segment ID from blob name
            # e.g., "topic/partition-0/12345.segment" -> "topic-p0-12345"
            parts = blob.name.split('/')
            if len(parts) == 3:
                offset = parts[2].replace('.segment', '')
                segment_id = f"{topic}-p{partition}-{offset}"
                segments.append(segment_id)
        
        return sorted(segments)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get Azure-specific metrics."""
        avg_copy_latency = sum(self.copy_latencies) / len(self.copy_latencies) if self.copy_latencies else 0
        avg_fetch_latency = sum(self.fetch_latencies) / len(self.fetch_latencies) if self.fetch_latencies else 0
        
        return {
            'plugin_type': 'azure_blob',
            'container_name': self.container_name,
            'bytes_written': self.bytes_written,
            'bytes_read': self.bytes_read,
            'copy_operations': self.copy_count,
            'fetch_operations': self.fetch_count,
            'delete_operations': self.delete_count,
            'avg_copy_latency_ms': avg_copy_latency,
            'avg_fetch_latency_ms': avg_fetch_latency
        }
    
    def close(self):
        """Clean up Azure client resources."""
        self.blob_service_client.close()
