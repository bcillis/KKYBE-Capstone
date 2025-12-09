# Kafka Remote Storage Plugin Testing Framework

A comprehensive Python application for testing and evaluating Kafka remote storage plugins (like LinkedIn's kafka-remote-storage-azure) with focus on performance metrics and cost optimization.

## Features

- **Plugin Testing Framework**: Modular interface to test different Kafka RemoteLogStorage implementations
- **Comprehensive Metrics Collection**:
  - Latency measurements (write, read, fetch)
  - Throughput tracking (reads/writes per second)
  - Request counts and sizes
  - Segment operations monitoring
- **Cloud Cost Simulation**: Calculate estimated costs based on cloud provider pricing (AWS S3, Azure Blob Storage, GCS)
- **Workload Generation**: Support for various test scenarios
  - Sequential writes/reads
  - Random access patterns
  - Transactional workloads
  - Mixed read/write workloads
- **Detailed Reporting**: Generate comprehensive reports with visualizations and cost breakdowns

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

## Quick Start

```bash
# Run a basic test
kafka-remote-test --config config/default.yaml

# Run with custom configuration
kafka-remote-test --config my_test_config.yaml --output-dir results/
```

## Configuration

Create a YAML configuration file to define your test scenarios:

```yaml
kafka:
  bootstrap_servers:
    - localhost:9092
  topic: test-topic
  partitions: 3
  replication_factor: 1

remote_storage:
  plugin_type: azure  # or s3, gcs
  connection:
    account_name: myaccount
    container_name: kafka-storage

workload:
  duration: 300  # seconds
  producer_count: 5
  consumer_count: 3
  message_size: 1024  # bytes
  messages_per_second: 1000

metrics:
  collection_interval: 5  # seconds
  percentiles: [50, 95, 99]

cost_simulation:
  cloud_provider: azure  # or aws, gcp
  region: us-east-1
```

## Architecture

The framework consists of several key components:

- **Plugin Adapters**: Interface with different remote storage implementations
- **Workload Generators**: Produce various test patterns
- **Metrics Collectors**: Gather performance data
- **Cost Calculators**: Estimate cloud storage costs
- **Report Generators**: Create comprehensive test reports

## Testing Different Plugins

The framework supports testing various Kafka tiered storage implementations:

1. LinkedIn's kafka-remote-storage-azure
2. Apache Kafka built-in tiered storage (KIP-405)
3. Custom RemoteLogStorage implementations

## Metrics Collected

### Latency Metrics
- Producer latency (P50, P95, P99)
- Consumer fetch latency
- Remote fetch latency
- Segment copy latency

### Throughput Metrics
- Messages/second produced
- Messages/second consumed
- Bytes/second written to remote storage
- Bytes/second read from remote storage

### Operational Metrics
- Segment copies to remote storage
- Segment fetches from remote storage
- Segment deletions
- Cache hit/miss ratios

### Cost Metrics
- Storage costs ($/GB/month)
- Request costs (PUT, GET, LIST operations)
- Data transfer costs
- Total estimated monthly cost

## Output

The framework generates:
1. CSV files with raw metrics
2. Summary JSON reports
3. Cost analysis reports
4. Performance comparison charts (if multiple runs)

## Example Usage

```python
from kafka_remote_tester import TestRunner, WorkloadConfig

# Configure test
config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-tiered-storage',
    duration=600,
    message_size=1024,
    producer_count=10
)

# Run test
runner = TestRunner(config)
results = runner.run()

# Generate report
results.generate_report('output/test_results.json')
```

## Contributing

This is a capstone project for SE 4450 at Western University. For questions or contributions, please contact the KKYBE team.

## License

MIT License
