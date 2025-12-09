# API Reference

Complete API documentation for the Kafka Remote Storage Testing Framework.

## Table of Contents

1. [Core Module](#core-module)
2. [Metrics Module](#metrics-module)
3. [Workloads Module](#workloads-module)
4. [Plugins Module](#plugins-module)
5. [CLI Reference](#cli-reference)
6. [Web API](#web-api)

## Core Module

### `kafka_remote_tester.core.config`

#### `WorkloadConfig`

Configuration for test workloads.

**Attributes:**
- `duration` (int): Test duration in seconds. Default: 300
- `producer_count` (int): Number of producers. Default: 1
- `consumer_count` (int): Number of consumers. Default: 1
- `message_size` (int): Message size in bytes. Default: 1024
- `messages_per_second` (int): Target throughput. Default: 100
- `workload_type` (str): Type of workload. Options: "sequential", "random", "transactional", "mixed"
- `bootstrap_servers` (list): Kafka broker addresses
- `topic` (str): Kafka topic name
- `enable_transactions` (bool): Enable transactional producers
- `transaction_size` (int): Messages per transaction

**Example:**
```python
config = WorkloadConfig(
    duration=600,
    producer_count=5,
    consumer_count=3,
    message_size=2048,
    messages_per_second=1000
)
```

#### `TestConfig`

Complete test configuration including Kafka, metrics, and cost settings.

**Class Methods:**
- `from_yaml(yaml_file: str) -> TestConfig`: Load from YAML file
- `to_yaml(yaml_file: str)`: Save to YAML file

**Example:**
```python
config = TestConfig.from_yaml('config/test.yaml')
config.workload.duration = 600
config.to_yaml('config/modified.yaml')
```

### `kafka_remote_tester.core.test_runner`

#### `TestRunner`

Main class for executing tests.

**Constructor:**
```python
TestRunner(config: WorkloadConfig, test_name: str = "kafka_test", 
           output_dir: str = "results")
```

**Methods:**

##### `run() -> TestResults`
Execute the test and return results.

**Returns:** `TestResults` object

**Example:**
```python
runner = TestRunner(config, test_name="my_test")
results = runner.run()
```

##### `from_yaml(yaml_file: str) -> TestRunner`
Create runner from YAML configuration.

**Example:**
```python
runner = TestRunner.from_yaml('config/test.yaml')
results = runner.run()
```

#### `TestResults`

Container for test results.

**Attributes:**
- `test_name` (str): Test name
- `config` (WorkloadConfig): Test configuration
- `metrics_summary` (dict): Aggregated metrics
- `cost_breakdown` (dict): Cost analysis
- `producer_stats` (list): Per-producer statistics
- `consumer_stats` (list): Per-consumer statistics
- `timestamp` (str): Test timestamp

**Methods:**

##### `to_dict() -> dict`
Convert results to dictionary.

##### `save_to_file(output_dir: str) -> str`
Save results to JSON file. Returns filepath.

##### `print_summary()`
Print human-readable summary to console.

## Metrics Module

### `kafka_remote_tester.metrics.collector`

#### `MetricsCollector`

Collects and aggregates performance metrics.

**Constructor:**
```python
MetricsCollector(collection_interval: int = 5)
```

**Methods:**

##### `start()`
Start metrics collection in background thread.

##### `stop()`
Stop metrics collection.

##### `record_latency(operation: str, latency_ms: float, size_bytes: int = 0)`
Record a latency measurement.

**Parameters:**
- `operation`: Operation type ("produce", "consume", "fetch", "copy", "delete")
- `latency_ms`: Latency in milliseconds
- `size_bytes`: Operation size in bytes

**Example:**
```python
collector = MetricsCollector()
collector.start()
collector.record_latency("produce", 12.5, 1024)
```

##### `record_segment_operation(operation: str)`
Record remote storage operations.

**Parameters:**
- `operation`: "copy", "fetch", or "delete"

##### `record_cache_access(hit: bool)`
Record cache hit or miss.

##### `get_latency_stats(operation: str = None, percentiles: list = None) -> dict`
Get latency statistics.

**Returns:**
```python
{
    'count': 1000,
    'mean': 12.5,
    'median': 10.2,
    'min': 5.1,
    'max': 45.6,
    'stdev': 8.3,
    'p50': 10.2,
    'p95': 25.4,
    'p99': 38.9
}
```

##### `get_throughput_stats(operation: str = None) -> dict`
Get throughput statistics.

**Returns:**
```python
{
    'total_operations': 10000,
    'total_bytes': 10485760,
    'avg_ops_per_second': 33.3,
    'avg_bytes_per_second': 34952.0,
    'avg_mb_per_second': 0.033
}
```

##### `get_remote_storage_stats() -> dict`
Get remote storage metrics.

**Returns:**
```python
{
    'segment_copies': 45,
    'segment_fetches': 12,
    'segment_deletes': 3,
    'cache_hits': 1234,
    'cache_misses': 89,
    'cache_hit_rate_percent': 93.28
}
```

##### `get_summary() -> dict`
Get complete metrics summary.

### `kafka_remote_tester.metrics.cost_calculator`

#### `CostCalculator`

Calculate cloud storage costs.

**Constructor:**
```python
CostCalculator(cloud_provider: str = "azure", region: str = "us-east-1",
               custom_pricing: dict = None)
```

**Parameters:**
- `cloud_provider`: "azure", "aws", or "gcp"
- `region`: Cloud region
- `custom_pricing`: Override default pricing

**Methods:**

##### `calculate_storage_cost(total_bytes: int, duration_days: float = 30) -> float`
Calculate storage cost.

##### `calculate_request_cost(put_count: int, get_count: int, list_count: int) -> dict`
Calculate request costs.

**Returns:**
```python
{
    'put': 0.0029,
    'get': 0.0005,
    'list': 0.0001
}
```

##### `calculate_total_cost(...) -> CostBreakdown`
Calculate complete cost breakdown.

**Parameters:**
- `storage_bytes`: Total storage
- `put_count`: PUT operations
- `get_count`: GET operations
- `list_count`: LIST operations
- `data_transfer_bytes`: Egress bytes
- `duration_days`: Test duration

**Returns:** `CostBreakdown` object

##### `estimate_from_metrics(metrics: dict, test_duration_seconds: int) -> CostBreakdown`
Estimate costs from collected metrics.

##### `project_monthly_cost(cost_breakdown: CostBreakdown, test_duration_seconds: int) -> CostBreakdown`
Project test costs to monthly estimates.

#### `CostBreakdown`

Cost breakdown dataclass.

**Attributes:**
- `storage_cost` (float)
- `put_request_cost` (float)
- `get_request_cost` (float)
- `list_request_cost` (float)
- `data_transfer_cost` (float)
- `total_cost` (float)

**Methods:**
- `to_dict() -> dict`: Convert to dictionary

## Workloads Module

### `kafka_remote_tester.workloads.producer`

#### `WorkloadProducer`

Base class for producers.

**Constructor:**
```python
WorkloadProducer(bootstrap_servers: list, topic: str, message_size: int = 1024,
                 producer_id: int = 0, metrics_callback: callable = None)
```

**Methods:**
- `start()`: Start producing
- `stop()`: Stop producing
- `get_stats() -> dict`: Get producer statistics

#### `SequentialProducer`

Producer with sequential keys.

**Additional Parameters:**
- `messages_per_second`: Target rate
- `duration`: Production duration

#### `RandomProducer`

Producer with random keys.

**Additional Parameters:**
- `key_space`: Size of key space

#### `TransactionalProducer`

Producer with transactional semantics.

**Additional Parameters:**
- `transaction_size`: Messages per transaction
- `transactional_id`: Transaction ID

### `kafka_remote_tester.workloads.consumer`

#### `WorkloadConsumer`

Consumer for testing.

**Constructor:**
```python
WorkloadConsumer(bootstrap_servers: list, topic: str, consumer_id: int = 0,
                 group_id: str = None, metrics_callback: callable = None)
```

**Methods:**
- `start(duration: int)`: Start consuming
- `stop()`: Stop consuming
- `get_stats() -> dict`: Get consumer statistics

#### `SeekingConsumer`

Consumer with random seeking.

**Additional Parameters:**
- `seek_pattern`: "random", "sequential", or "backward"

## Plugins Module

### `kafka_remote_tester.plugins.base`

#### `RemoteStoragePlugin`

Abstract base class for plugins.

**Methods (must implement):**

##### `copy_segment(segment: SegmentMetadata, data: bytes) -> str`
Upload segment to remote storage.

##### `fetch_segment(segment_id: str, offset: int = None, length: int = None) -> bytes`
Download segment from remote storage.

##### `delete_segment(segment_id: str) -> bool`
Delete segment from remote storage.

##### `list_segments(topic: str, partition: int) -> list`
List segments for topic-partition.

##### `get_metrics() -> dict`
Get plugin-specific metrics.

##### `close()`
Clean up resources.

#### `SegmentMetadata`

Segment metadata dataclass.

**Attributes:**
- `topic` (str)
- `partition` (int)
- `base_offset` (int)
- `size_bytes` (int)
- `segment_id` (str)

## CLI Reference

### `kafka-remote-test`

Command-line interface for running tests.

**Usage:**
```bash
kafka-remote-test [OPTIONS]
```

**Options:**

#### Configuration
- `--config, -c FILE`: Load from YAML file
- `--quick, -q`: Quick test with defaults

#### Kafka
- `--bootstrap-servers, -b SERVERS`: Broker addresses (space-separated)
- `--topic, -t TOPIC`: Topic name

#### Workload
- `--duration, -d SECONDS`: Test duration
- `--producers, -p COUNT`: Producer count
- `--consumers COUNT`: Consumer count
- `--message-size, -s BYTES`: Message size
- `--messages-per-second, -r RATE`: Target throughput
- `--workload-type, -w TYPE`: Workload type
- `--enable-transactions`: Enable transactions

#### Output
- `--output-dir, -o DIR`: Output directory
- `--test-name, -n NAME`: Test name
- `--verbose, -v`: Verbose logging
- `--version`: Show version

**Examples:**

```bash
# Quick test
kafka-remote-test --quick

# Custom test
kafka-remote-test -b localhost:9092 -t test-topic -d 300 -p 5 -c 3

# From config file
kafka-remote-test --config config/test.yaml

# With verbose logging
kafka-remote-test --quick -v
```

## Web API

### REST Endpoints

#### GET `/`
Main page (HTML).

#### GET `/history`
History page (HTML).

#### GET `/api/tests`
List all test runs.

**Response:**
```json
[
  {
    "id": "20241209_143022",
    "test_name": "my_test",
    "timestamp": "2024-12-09T14:30:22",
    "status": "completed",
    "config": { ... },
    "metrics": { ... },
    "cost": { ... }
  }
]
```

#### GET `/api/test/<id>`
Get specific test details.

**Response:**
```json
{
  "id": "20241209_143022",
  "test_name": "my_test",
  "timestamp": "2024-12-09T14:30:22",
  "status": "completed",
  "config": { ... },
  "metrics": { ... },
  "cost": { ... }
}
```

#### GET `/api/status`
Get current test status.

**Response:**
```json
{
  "running": true,
  "current_test": {
    "id": "20241209_143022",
    "status": "running",
    "started_at": "2024-12-09T14:30:22"
  }
}
```

#### POST `/api/run-test`
Start a new test.

**Request Body:**
```json
{
  "bootstrap_servers": ["localhost:9092"],
  "topic": "test-topic",
  "duration": 300,
  "producer_count": 5,
  "consumer_count": 3,
  "message_size": 2048,
  "messages_per_second": 1000,
  "workload_type": "random"
}
```

**Response:**
```json
{
  "test_id": "20241209_143022",
  "status": "started"
}
```

#### POST `/api/stop-test`
Stop current test.

**Response:**
```json
{
  "status": "stopping"
}
```

## Type Definitions

### Metrics Dictionary Structure

```python
{
    'latency': {
        'produce': {
            'count': int,
            'mean': float,
            'median': float,
            'min': float,
            'max': float,
            'stdev': float,
            'p50': float,
            'p95': float,
            'p99': float
        },
        'consume': { ... },
        'fetch': { ... }
    },
    'throughput': {
        'produce': {
            'total_operations': int,
            'total_bytes': int,
            'avg_ops_per_second': float,
            'avg_bytes_per_second': float,
            'avg_mb_per_second': float
        },
        'consume': { ... }
    },
    'remote_storage': {
        'segment_copies': int,
        'segment_fetches': int,
        'segment_deletes': int,
        'cache_hits': int,
        'cache_misses': int,
        'cache_hit_rate_percent': float
    }
}
```

### Cost Dictionary Structure

```python
{
    'storage_cost': float,
    'put_request_cost': float,
    'get_request_cost': float,
    'list_request_cost': float,
    'data_transfer_cost': float,
    'total_cost': float,
    'monthly_projection': {
        'storage_cost': float,
        'put_request_cost': float,
        'get_request_cost': float,
        'list_request_cost': float,
        'data_transfer_cost': float,
        'total_cost': float
    }
}
```

## Error Handling

All methods may raise:
- `ValueError`: Invalid parameters
- `FileNotFoundError`: Missing segments
- `KafkaError`: Kafka connection/operation errors
- `Exception`: Other runtime errors

Always wrap calls in try-except blocks:

```python
try:
    results = runner.run()
except KafkaError as e:
    print(f"Kafka error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

---

For more examples and tutorials, see the [User Guide](USER_GUIDE.md) and [tutorials](tutorials/) directory.
