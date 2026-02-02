"""
AWS S3 based remote storage plugin.
"""

import time
from typing import Dict, Any, Optional, List
import boto3
from botocore.exceptions import ClientError

from kafka_remote_tester.plugins.base import RemoteStoragePlugin, SegmentMetadata


class S3RemoteStoragePlugin(RemoteStoragePlugin):
    """
    AWS S3 implementation of Kafka remote storage.
    
    Compatible with Apache Kafka's S3-based tiered storage.
    """
    
    def _initialize(self):
        """Initialize S3 client."""
        aws_access_key = self.config.get('aws_access_key_id')
        aws_secret_key = self.config.get('aws_secret_access_key')
        region = self.config.get('region', 'us-east-1')
        bucket_name = self.config.get('bucket_name', 'kafka-remote-storage')
        
        # Create S3 client
        if aws_access_key and aws_secret_key:
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=aws_access_key,
                aws_secret_access_key=aws_secret_key,
                region_name=region
            )
        else:
            # Use default credentials (IAM role, environment variables, etc.)
            self.s3_client = boto3.client('s3', region_name=region)
        
        self.bucket_name = bucket_name
        self.region = region
        
        # Create bucket if it doesn't exist
        try:
            self.s3_client.head_bucket(Bucket=bucket_name)
        except ClientError:
            try:
                if region == 'us-east-1':
                    self.s3_client.create_bucket(Bucket=bucket_name)
                else:
                    self.s3_client.create_bucket(
                        Bucket=bucket_name,
                        CreateBucketConfiguration={'LocationConstraint': region}
                    )
            except ClientError:
                pass  # Bucket might exist or permission issue
        
        # Metrics
        self.bytes_written = 0
        self.bytes_read = 0
        self.copy_count = 0
        self.fetch_count = 0
        self.delete_count = 0
        self.copy_latencies = []
        self.fetch_latencies = []
    
    def _get_object_key(self, segment_id: str) -> str:
        """Get S3 object key for segment."""
        # Use hierarchical structure: topic/partition/offset
        parts = segment_id.split('-')
        if len(parts) >= 3:
            topic = parts[0]
            partition = parts[1].replace('p', '')
            offset = parts[2]
            return f"kafka-segments/{topic}/partition-{partition}/{offset}.log"
        return f"kafka-segments/{segment_id}.log"
    
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """Upload segment to S3."""
        start_time = time.time()
        
        segment_id = f"{segment.topic}-p{segment.partition}-{segment.base_offset}"
        object_key = self._get_object_key(segment_id)
        
        # Upload with metadata
        metadata = {
            'topic': segment.topic,
            'partition': str(segment.partition),
            'base-offset': str(segment.base_offset),
            'size-bytes': str(segment.size_bytes)
        }
        
        self.s3_client.put_object(
            Bucket=self.bucket_name,
            Key=object_key,
            Body=data,
            Metadata=metadata
        )
        
        # Update metrics
        self.bytes_written += len(data)
        self.copy_count += 1
        latency_ms = (time.time() - start_time) * 1000
        self.copy_latencies.append(latency_ms)
        
        return segment_id
    
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """Download segment from S3."""
        start_time = time.time()
        
        object_key = self._get_object_key(segment_id)
        
        try:
            # Prepare range request if needed
            kwargs = {'Bucket': self.bucket_name, 'Key': object_key}
            
            if offset is not None or length is not None:
                start_byte = offset or 0
                if length is not None:
                    end_byte = start_byte + length - 1
                    kwargs['Range'] = f'bytes={start_byte}-{end_byte}'
                else:
                    kwargs['Range'] = f'bytes={start_byte}-'
            
            response = self.s3_client.get_object(**kwargs)
            data = response['Body'].read()
            
            # Update metrics
            self.bytes_read += len(data)
            self.fetch_count += 1
            latency_ms = (time.time() - start_time) * 1000
            self.fetch_latencies.append(latency_ms)
            
            return data
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise FileNotFoundError(f"Segment {segment_id} not found in S3")
            raise
    
    def delete_segment(self, segment_id: str) -> bool:
        """Delete segment from S3."""
        object_key = self._get_object_key(segment_id)
        
        try:
            self.s3_client.delete_object(
                Bucket=self.bucket_name,
                Key=object_key
            )
            self.delete_count += 1
            return True
        except ClientError:
            return False
    
    def list_segments(self, topic: str, partition: int) -> List[str]:
        """List all segments for a topic-partition."""
        prefix = f"kafka-segments/{topic}/partition-{partition}/"
        segments = []
        
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=prefix)
            
            for page in pages:
                if 'Contents' not in page:
                    continue
                
                for obj in page['Contents']:
                    # Extract segment ID from key
                    # e.g., "kafka-segments/topic/partition-0/12345.log" -> "topic-p0-12345"
                    key_parts = obj['Key'].split('/')
                    if len(key_parts) >= 4:
                        offset = key_parts[-1].replace('.log', '')
                        segment_id = f"{topic}-p{partition}-{offset}"
                        segments.append(segment_id)
        
        except ClientError:
            pass
        
        return sorted(segments)
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get S3-specific metrics."""
        avg_copy_latency = sum(self.copy_latencies) / len(self.copy_latencies) if self.copy_latencies else 0
        avg_fetch_latency = sum(self.fetch_latencies) / len(self.fetch_latencies) if self.fetch_latencies else 0
        
        return {
            'plugin_type': 's3',
            'bucket_name': self.bucket_name,
            'region': self.region,
            'bytes_written': self.bytes_written,
            'bytes_read': self.bytes_read,
            'copy_operations': self.copy_count,
            'fetch_operations': self.fetch_count,
            'delete_operations': self.delete_count,
            'avg_copy_latency_ms': avg_copy_latency,
            'avg_fetch_latency_ms': avg_fetch_latency
        }
    
    def close(self):
        """Clean up S3 client resources."""
        pass  # boto3 clients don't need explicit cleanup
