# Plugin Development Guide

Learn how to develop custom remote storage plugins for the Kafka Remote Storage Testing Framework.

## Table of Contents

1. [Introduction](#introduction)
2. [Plugin Architecture](#plugin-architecture)
3. [Creating a Plugin](#creating-a-plugin)
4. [Testing Your Plugin](#testing-your-plugin)
5. [Best Practices](#best-practices)
6. [Examples](#examples)

## Introduction

The framework uses a plugin architecture to support different remote storage backends. This allows you to:

- Test proprietary storage solutions
- Evaluate new cloud providers
- Prototype storage optimizations
- Compare different implementations

## Plugin Architecture

### Base Class

All plugins inherit from `RemoteStoragePlugin`:

```python
from kafka_remote_tester.plugins.base import RemoteStoragePlugin, SegmentMetadata
```

### Required Methods

Every plugin must implement these methods:

1. `_initialize()` - Setup resources
2. `copy_segment()` - Upload segment
3. `fetch_segment()` - Download segment
4. `delete_segment()` - Delete segment
5. `list_segments()` - List segments
6. `get_metrics()` - Return metrics
7. `close()` - Cleanup (optional)

## Creating a Plugin

### Step 1: Define Your Plugin Class

```python
from kafka_remote_tester.plugins.base import RemoteStoragePlugin, SegmentMetadata
from typing import Dict, Any, Optional, List
import time

class MyCustomPlugin(RemoteStoragePlugin):
    """My custom remote storage plugin."""
    
    def _initialize(self):
        """Initialize your storage backend."""
        # Get configuration
        self.endpoint = self.config.get('endpoint')
        self.credentials = self.config.get('credentials')
        
        # Setup client
        self.client = create_client(self.endpoint, self.credentials)
        
        # Initialize metrics
        self.bytes_written = 0
        self.bytes_read = 0
        self.operations = {
            'copy': 0,
            'fetch': 0,
            'delete': 0
        }
        self.latencies = []
```

### Step 2: Implement Copy Operation

```python
    def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
        """Upload segment to remote storage."""
        start_time = time.time()
        
        # Generate unique segment ID
        segment_id = f"{segment.topic}-p{segment.partition}-{segment.base_offset}"
        
        # Upload to your storage
        self.client.upload(
            key=segment_id,
            data=data,
            metadata={
                'topic': segment.topic,
                'partition': segment.partition,
                'offset': segment.base_offset
            }
        )
        
        # Track metrics
        self.bytes_written += len(data)
        self.operations['copy'] += 1
        latency_ms = (time.time() - start_time) * 1000
        self.latencies.append(('copy', latency_ms))
        
        return segment_id
```

### Step 3: Implement Fetch Operation

```python
    def fetch_segment(self, segment_id: str, offset: Optional[int] = None,
                     length: Optional[int] = None) -> bytes:
        """Download segment from remote storage."""
        start_time = time.time()
        
        # Download from your storage
        if offset is not None or length is not None:
            # Range read
            data = self.client.download_range(
                key=segment_id,
                start=offset or 0,
                length=length
            )
        else:
            # Full read
            data = self.client.download(key=segment_id)
        
        # Track metrics
        self.bytes_read += len(data)
        self.operations['fetch'] += 1
        latency_ms = (time.time() - start_time) * 1000
        self.latencies.append(('fetch', latency_ms))
        
        return data
```

### Step 4: Implement Delete Operation

```python
    def delete_segment(self, segment_id: str) -> bool:
        """Delete segment from remote storage."""
        try:
            self.client.delete(key=segment_id)
            self.operations['delete'] += 1
            return True
        except Exception as e:
            print(f"Delete failed: {e}")
            return False
```

### Step 5: Implement List Operation

```python
    def list_segments(self, topic: str, partition: int) -> List[str]:
        """List all segments for a topic-partition."""
        prefix = f"{topic}-p{partition}-"
        
        # List objects with prefix
        objects = self.client.list(prefix=prefix)
        
        # Extract segment IDs
        segment_ids = [obj.key for obj in objects]
        
        return sorted(segment_ids)
```

### Step 6: Implement Metrics

```python
    def get_metrics(self) -> Dict[str, Any]:
        """Get plugin-specific metrics."""
        # Calculate latencies by operation
        copy_latencies = [l for op, l in self.latencies if op == 'copy']
        fetch_latencies = [l for op, l in self.latencies if op == 'fetch']
        
        return {
            'plugin_type': 'my_custom_plugin',
            'bytes_written': self.bytes_written,
            'bytes_read': self.bytes_read,
            'copy_operations': self.operations['copy'],
            'fetch_operations': self.operations['fetch'],
            'delete_operations': self.operations['delete'],
            'avg_copy_latency_ms': sum(copy_latencies) / len(copy_latencies) if copy_latencies else 0,
            'avg_fetch_latency_ms': sum(fetch_latencies) / len(fetch_latencies) if fetch_latencies else 0,
            'endpoint': self.endpoint
        }
```

### Step 7: Cleanup

```python
    def close(self):
        """Clean up resources."""
        if self.client:
            self.client.close()
```

## Testing Your Plugin

### Unit Tests

```python
import pytest
from my_plugin import MyCustomPlugin
from kafka_remote_tester.plugins.base import SegmentMetadata

def test_plugin_initialization():
    """Test plugin initialization."""
    config = {'endpoint': 'http://localhost:9000', 'credentials': 'test'}
    plugin = MyCustomPlugin(config)
    assert plugin.endpoint == 'http://localhost:9000'

def test_copy_and_fetch():
    """Test copy and fetch operations."""
    plugin = MyCustomPlugin(test_config)
    
    # Create test segment
    segment = SegmentMetadata(
        topic='test-topic',
        partition=0,
        base_offset=0,
        size_bytes=1024,
        segment_id='test'
    )
    
    # Copy
    test_data = b'x' * 1024
    segment_id = plugin.copy_segment(segment, test_data)
    
    # Fetch
    fetched_data = plugin.fetch_segment(segment_id)
    assert fetched_data == test_data
    
    # Delete
    assert plugin.delete_segment(segment_id) is True
    
    # Check metrics
    metrics = plugin.get_metrics()
    assert metrics['copy_operations'] == 1
    assert metrics['fetch_operations'] == 1
    
    plugin.close()
```

### Integration Test with Framework

```python
from kafka_remote_tester import TestRunner, WorkloadConfig
from my_plugin import MyCustomPlugin

def test_with_framework():
    """Test plugin with framework."""
    # Configure test
    config = WorkloadConfig(
        bootstrap_servers=['localhost:9092'],
        topic='plugin-test',
        duration=60,
        producer_count=2,
        consumer_count=2
    )
    
    # Run test
    runner = TestRunner(config, test_name='plugin_test')
    results = runner.run()
    
    # Verify results
    assert results.metrics_summary['throughput']['produce']['total_operations'] > 0
    print(results.cost_breakdown)
```

## Best Practices

### 1. Error Handling

```python
def fetch_segment(self, segment_id: str, offset=None, length=None) -> bytes:
    try:
        data = self.client.download(segment_id)
        return data
    except ObjectNotFoundError:
        raise FileNotFoundError(f"Segment {segment_id} not found")
    except Exception as e:
        # Log error
        logger.error(f"Fetch failed: {e}")
        raise
```

### 2. Retry Logic

```python
def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return self._upload(segment, data)
        except TransientError as e:
            if attempt == max_retries - 1:
                raise
            time.sleep(2 ** attempt)  # Exponential backoff
```

### 3. Connection Pooling

```python
def _initialize(self):
    self.client = create_client(
        endpoint=self.endpoint,
        max_connections=10,
        connection_timeout=5,
        read_timeout=30
    )
```

### 4. Compression

```python
import gzip

def copy_segment(self, segment: SegmentMetadata, data: bytes) -> str:
    # Compress data before upload
    compressed = gzip.compress(data)
    segment_id = self._upload(segment, compressed)
    
    # Track compression ratio
    self.compression_ratio = len(data) / len(compressed)
    
    return segment_id

def fetch_segment(self, segment_id: str, offset=None, length=None) -> bytes:
    compressed = self._download(segment_id)
    return gzip.decompress(compressed)
```

### 5. Caching

```python
from functools import lru_cache

def _initialize(self):
    self.cache = {}
    self.cache_hits = 0
    self.cache_misses = 0

def fetch_segment(self, segment_id: str, offset=None, length=None) -> bytes:
    # Check cache
    if offset is None and length is None:
        if segment_id in self.cache:
            self.cache_hits += 1
            return self.cache[segment_id]
        self.cache_misses += 1
    
    # Fetch from storage
    data = self._download(segment_id)
    
    # Update cache
    if len(self.cache) < 100:  # Limit cache size
        self.cache[segment_id] = data
    
    return data
```

### 6. Metrics Collection

```python
def get_metrics(self) -> Dict[str, Any]:
    """Comprehensive metrics."""
    return {
        # Basic metrics
        'bytes_written': self.bytes_written,
        'bytes_read': self.bytes_read,
        
        # Operation counts
        'copy_operations': self.operations['copy'],
        'fetch_operations': self.operations['fetch'],
        'delete_operations': self.operations['delete'],
        
        # Latencies
        'avg_copy_latency_ms': self._avg_latency('copy'),
        'p95_copy_latency_ms': self._p95_latency('copy'),
        'avg_fetch_latency_ms': self._avg_latency('fetch'),
        'p95_fetch_latency_ms': self._p95_latency('fetch'),
        
        # Cache metrics
        'cache_hits': self.cache_hits,
        'cache_misses': self.cache_misses,
        'cache_hit_rate': self.cache_hits / (self.cache_hits + self.cache_misses) if self.cache_hits + self.cache_misses > 0 else 0,
        
        # Errors
        'error_count': self.error_count,
        'retry_count': self.retry_count,
        
        # Storage-specific
        'endpoint': self.endpoint,
        'compression_enabled': self.compression_enabled,
        'avg_compression_ratio': self.compression_ratio
    }
```

## Examples

### Example 1: Redis-based Plugin

```python
import redis
from kafka_remote_tester.plugins.base import RemoteStoragePlugin

class RedisPlugin(RemoteStoragePlugin):
    """Redis-based remote storage plugin."""
    
    def _initialize(self):
        self.redis = redis.Redis(
            host=self.config.get('host', 'localhost'),
            port=self.config.get('port', 6379),
            db=self.config.get('db', 0)
        )
    
    def copy_segment(self, segment, data):
        segment_id = f"{segment.topic}:{segment.partition}:{segment.base_offset}"
        self.redis.set(segment_id, data)
        return segment_id
    
    def fetch_segment(self, segment_id, offset=None, length=None):
        data = self.redis.get(segment_id)
        if data is None:
            raise FileNotFoundError(f"Segment {segment_id} not found")
        return data[offset:offset+length] if offset else data
    
    def delete_segment(self, segment_id):
        return self.redis.delete(segment_id) > 0
    
    def list_segments(self, topic, partition):
        pattern = f"{topic}:{partition}:*"
        return [key.decode() for key in self.redis.keys(pattern)]
    
    def get_metrics(self):
        info = self.redis.info()
        return {
            'plugin_type': 'redis',
            'redis_memory_used': info['used_memory'],
            'redis_keys': info['db0']['keys'] if 'db0' in info else 0
        }
```

### Example 2: MinIO Plugin

```python
from minio import Minio
from kafka_remote_tester.plugins.base import RemoteStoragePlugin
import io

class MinIOPlugin(RemoteStoragePlugin):
    """MinIO (S3-compatible) plugin."""
    
    def _initialize(self):
        self.client = Minio(
            self.config.get('endpoint', 'localhost:9000'),
            access_key=self.config.get('access_key'),
            secret_key=self.config.get('secret_key'),
            secure=self.config.get('secure', False)
        )
        self.bucket = self.config.get('bucket', 'kafka-segments')
        
        # Create bucket if not exists
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)
    
    def copy_segment(self, segment, data):
        segment_id = f"{segment.topic}/{segment.partition}/{segment.base_offset}.log"
        self.client.put_object(
            self.bucket,
            segment_id,
            io.BytesIO(data),
            len(data)
        )
        return segment_id
    
    def fetch_segment(self, segment_id, offset=None, length=None):
        response = self.client.get_object(self.bucket, segment_id)
        data = response.read()
        response.close()
        response.release_conn()
        return data[offset:offset+length] if offset else data
```

## Packaging Your Plugin

Create a `setup.py`:

```python
from setuptools import setup, find_packages

setup(
    name='kafka-remote-my-plugin',
    version='0.1.0',
    packages=find_packages(),
    install_requires=[
        'kafka-remote-storage-tester',
        'your-storage-library',
    ],
)
```

## Contributing

To contribute your plugin:

1. Create a pull request
2. Include tests
3. Add documentation
4. Provide example configuration

---

For more information, see the [API Reference](API_REFERENCE.md) and [examples](../examples/).
