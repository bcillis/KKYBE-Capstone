# Kafka Remote Storage Plugin Implementations

This directory contains reference implementations of Kafka remote storage plugins that can be tested using the `kafka_remote_tester` framework.

## Available Plugins

### 1. LocalFileRemoteStoragePlugin
A local file-based implementation for testing without cloud dependencies.

**Use Cases:**
- Development and debugging
- CI/CD testing
- Performance benchmarking (pure I/O)
- No cloud costs

**Configuration:**
```python
config = {
    'base_path': '/tmp/kafka_remote_storage'
}
```

### 2. AzureRemoteStoragePlugin
Azure Blob Storage implementation compatible with LinkedIn's kafka-remote-storage-azure approach.

**Use Cases:**
- Production Azure environments
- Azure cost optimization testing
- Azure-specific performance testing

**Configuration:**
```python
config = {
    'connection_string': 'DefaultEndpointsProtocol=https;AccountName=...',
    # OR
    'account_url': 'https://myaccount.blob.core.windows.net',
    'container_name': 'kafka-remote-storage'
}
```

**Environment Variables:**
- `AZURE_STORAGE_CONNECTION_STRING`
- `AZURE_STORAGE_KEY`

### 3. S3RemoteStoragePlugin
AWS S3 implementation for Kafka tiered storage.

**Use Cases:**
- Production AWS environments
- S3 cost optimization testing
- Multi-region testing

**Configuration:**
```python
config = {
    'aws_access_key_id': 'YOUR_ACCESS_KEY',
    'aws_secret_access_key': 'YOUR_SECRET_KEY',
    'region': 'us-east-1',
    'bucket_name': 'kafka-remote-storage'
}
```

**Environment Variables:**
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_DEFAULT_REGION`

## Testing Plugins

### Quick Test with Local Plugin

```python
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin
from kafka_remote_tester.plugins.base import SegmentMetadata

# Initialize plugin
config = {'base_path': '/tmp/kafka_test'}
plugin = LocalFileRemoteStoragePlugin(config)

# Create test segment
segment = SegmentMetadata(
    topic='test-topic',
    partition=0,
    base_offset=0,
    size_bytes=1024,
    segment_id='test-segment-0'
)

# Copy data
data = b'x' * 1024
segment_id = plugin.copy_segment(segment, data)

# Fetch data back
fetched_data = plugin.fetch_segment(segment_id)

# Get metrics
metrics = plugin.get_metrics()
print(metrics)

# Cleanup
plugin.delete_segment(segment_id)
plugin.close()
```

### Full Integration Test

```python
from kafka_remote_tester import TestRunner, WorkloadConfig
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin

# Configure test
config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='plugin-test-topic',
    duration=120,
    producer_count=3,
    consumer_count=2,
    message_size=2048,
    messages_per_second=500
)

# Run test
runner = TestRunner(
    config=config,
    test_name='local_plugin_test',
    output_dir='results/plugin_tests'
)

results = runner.run()
```

## Plugin Interface

All plugins implement the `RemoteStoragePlugin` base class with these methods:

- `copy_segment(segment, data)` - Upload segment to remote storage
- `fetch_segment(segment_id, offset, length)` - Download segment (with optional range)
- `delete_segment(segment_id)` - Delete segment from remote storage
- `list_segments(topic, partition)` - List all segments for a topic-partition
- `get_metrics()` - Get plugin-specific performance metrics
- `close()` - Clean up resources

## Metrics Collected

Each plugin collects:
- Bytes written/read
- Operation counts (copy, fetch, delete)
- Latency measurements (avg, p50, p95, p99)
- Storage-specific metrics (container names, paths, etc.)

## Performance Considerations

### Local Plugin
- **Fastest** for testing (no network latency)
- Limited by local disk I/O
- Good for baseline benchmarks

### Azure Plugin
- Network latency to Azure region
- Blob Storage tier affects cost/performance
- Consider using cache for hot data

### S3 Plugin
- Network latency to AWS region
- S3 storage class affects cost/performance
- Consider S3 Transfer Acceleration for global access

## Cost Optimization Tips

1. **Use lifecycle policies** to move old segments to cheaper storage tiers
2. **Enable compression** before uploading segments
3. **Batch operations** where possible to reduce request costs
4. **Monitor cache hit rates** to optimize cache size
5. **Use regional buckets/containers** near your Kafka cluster
