# Kafka Remote Storage Testing Framework - User Guide

Welcome to the comprehensive user guide for the Kafka Remote Storage Testing Framework. This guide will help you get started with testing your Kafka remote storage plugins.

## Table of Contents

1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Quick Start](#quick-start)
4. [Configuration](#configuration)
5. [Running Tests](#running-tests)
6. [Understanding Results](#understanding-results)
7. [Web Interface](#web-interface)
8. [Advanced Usage](#advanced-usage)
9. [Troubleshooting](#troubleshooting)

## Web app instructions

Go to `docs/WEBAPP.md`

## Object Store Client Insturctions

Go to `docs/OBJECT_STORE_CLIENT.md`

## Test Harness Instructions

Go to `HARNESS_PLUGIN_TESTING.md` and `HARNESS_README.md`

## Deployment

https://2a0e326a.kkybe.pages.dev/

## Introduction

This framework helps you:

- Test different Kafka remote storage plugin implementations
- Measure performance metrics (latency, throughput)
- Estimate cloud storage costs
- Compare different configurations
- Evaluate tiered storage strategies

### Key Features

- ✅ Modular plugin architecture
- ✅ Comprehensive metrics collection
- ✅ Cloud cost simulation (Azure, AWS, GCP)
- ✅ Multiple workload patterns
- ✅ Professional web interface
- ✅ CLI and programmatic APIs
- ✅ Detailed reporting

## Installation

### Prerequisites

- Python 3.8 or higher
- Access to a Kafka cluster (or local development setup)
- (Optional) Cloud storage credentials for Azure/AWS testing

### Install from Source

```bash
# Clone the repository
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git
cd KKYBE

# Install dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .
```

### Verify Installation

```bash
# Check CLI is available
kafka-remote-test --version

# Run unit tests
pytest test/unit/ -v
```

## Quick Start

### 1. Using the CLI

Run a quick test with default settings:

```bash
kafka-remote-test --quick --duration 60
```

Run with custom parameters:

```bash
kafka-remote-test \
  --bootstrap-servers localhost:9092 \
  --topic test-tiered-storage \
  --duration 300 \
  --producers 5 \
  --consumers 3 \
  --message-size 2048 \
  --messages-per-second 1000 \
  --workload-type random \
  --output-dir results/my_test
```

### 2. Using Configuration Files

Create a YAML configuration file:

```yaml
# my_test.yaml
kafka:
  bootstrap_servers:
    - localhost:9092
  topic: test-topic
  partitions: 3

workload:
  duration: 300
  producer_count: 5
  consumer_count: 3
  message_size: 2048
  messages_per_second: 1000
  workload_type: random
```

Run the test:

```bash
kafka-remote-test --config my_test.yaml
```

### 3. Using Python API

```python
from kafka_remote_tester import TestRunner, WorkloadConfig

# Create configuration
config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-topic',
    duration=300,
    producer_count=5,
    consumer_count=3,
    message_size=2048,
    messages_per_second=1000,
    workload_type='random'
)

# Run test
runner = TestRunner(
    config=config,
    test_name='my_test',
    output_dir='results'
)

results = runner.run()

# Access results
print(f"Average produce latency: {results.metrics_summary['latency']['produce']['mean']:.2f} ms")
print(f"Total cost: ${results.cost_breakdown['total_cost']:.4f}")
```

### 4. Using Web Interface

```bash
# Start web server
cd web_interface
python app.py

# Open browser to http://localhost:8080
```

## Configuration

### Workload Types

#### Sequential

- Keys are generated sequentially
- Best for testing ordered writes
- Predictable access patterns

```yaml
workload:
  workload_type: sequential
  key_distribution: sequential
```

#### Random

- Random key generation
- Simulates random access patterns
- Good for cache testing

```yaml
workload:
  workload_type: random
  key_distribution: uniform # or zipfian
```

#### Transactional

- Uses Kafka transactions
- Tests exactly-once semantics
- Higher latency, guaranteed ordering

```yaml
workload:
  workload_type: transactional
  enable_transactions: true
  transaction_size: 100
```

#### Mixed

- Combines reads and writes
- Random seeking for consumers
- Most realistic workload

```yaml
workload:
  workload_type: mixed
  key_distribution: zipfian
```

### Key Distribution Patterns

- **Uniform**: All keys equally likely
- **Zipfian**: 80/20 distribution (hot keys)
- **Sequential**: Incrementing keys

### Message Sizes

Choose appropriate message sizes for your use case:

- **Small** (64-256 bytes): Metadata, events
- **Medium** (1-4 KB): Standard messages
- **Large** (10-100 KB): Documents, aggregates
- **Very Large** (1+ MB): Files, images

### Duration and Load

Consider these factors:

- **Short tests** (1-5 min): Quick validation
- **Medium tests** (10-30 min): Performance benchmarking
- **Long tests** (1+ hour): Stability, cost analysis

## Running Tests

### Test Execution Flow

1. **Initialization**: Connect to Kafka, validate configuration
2. **Warmup**: Brief period to stabilize
3. **Execution**: Run producers and consumers
4. **Collection**: Gather metrics continuously
5. **Analysis**: Calculate statistics and costs
6. **Reporting**: Save results and display summary

### Monitoring Progress

During test execution, you'll see:

```
Starting test: my_test
Starting 5 producers...
Starting 3 consumers...
Running test for 300 seconds...
Test progress: 30s elapsed, 270s remaining
Test progress: 60s elapsed, 240s remaining
...
Test duration completed, stopping workloads...
Collecting results...
```

### Output Files

Tests generate these files:

```
results/
├── my_test_20241209_143022.json    # Complete results
└── ...
```

## Understanding Results

### Latency Metrics

```
LATENCY METRICS
────────────────
PRODUCE:
  Count: 150000
  Mean: 12.45 ms
  Median: 10.23 ms
  P95: 25.67 ms
  P99: 45.12 ms

CONSUME:
  Count: 148500
  Mean: 8.34 ms
  P95: 18.90 ms
  P99: 32.45 ms
```

**Interpretation:**

- **Mean**: Average latency (can be skewed by outliers)
- **Median (P50)**: Middle value (more representative)
- **P95**: 95% of requests faster than this
- **P99**: 99% of requests faster than this

**Good values:**

- Produce P95 < 50ms
- Consume P95 < 30ms
- P99/P95 ratio < 2 (consistent performance)

### Throughput Metrics

```
THROUGHPUT METRICS
──────────────────
PRODUCE:
  Total Operations: 150000
  Total Bytes: 307,200,000
  Ops/sec: 500.00
  MB/sec: 1.02
```

**Key Indicators:**

- **Ops/sec**: Messages per second
- **MB/sec**: Bandwidth utilization
- Compare to target rates

### Remote Storage Metrics

```
REMOTE STORAGE METRICS
──────────────────────
Segment Copies: 45
Segment Fetches: 12
Segment Deletes: 3
Cache Hits: 1,234
Cache Misses: 89
Cache Hit Rate: 93.28%
```

**What to look for:**

- **High cache hit rate** (>90%): Good cache sizing
- **Frequent fetches**: May need more local retention
- **Many copies**: Consider segment size tuning

### Cost Breakdown

```
COST BREAKDOWN
──────────────
Storage Cost: $0.0184
PUT Request Cost: $0.0029
GET Request Cost: $0.0005
LIST Request Cost: $0.0001
Data Transfer Cost: $0.0435
TOTAL COST: $0.0654

Projected Monthly Cost: $56.38
```

**Cost Optimization Tips:**

1. Increase segment size to reduce PUT operations
2. Tune cache size to minimize GET operations
3. Use regional storage near Kafka cluster
4. Consider lifecycle policies for old data

## Web Interface

### Starting the Server

```bash
cd web_interface
python app.py        # Default port 8080
python app.py 8000   # Custom port
```

### Running Tests

1. Navigate to http://localhost:8080
2. Configure test parameters in the form
3. Click "Start Test"
4. Monitor progress in real-time
5. View results in Test History

### Viewing Results

1. Click "Test History" in sidebar
2. Browse past test runs
3. Click any test for detailed metrics
4. View cost projections and configurations

### Features

- ✅ Real-time test status
- ✅ Historical test data
- ✅ Detailed metric visualization
- ✅ Cost analysis
- ✅ Configuration presets
- ✅ Export-ready data

## Advanced Usage

### Comparing Configurations

Run multiple tests with different settings:

```python
from examples.compare_plugins import run_comparison_test

# Test different cache sizes
configs = [
    {'name': 'no_cache', 'cache_size': 0},
    {'name': 'small_cache', 'cache_size': 512},
    {'name': 'large_cache', 'cache_size': 2048},
]

for config in configs:
    run_comparison_test(config['name'], config)
```

### Custom Metrics Collection

```python
from kafka_remote_tester.metrics.collector import MetricsCollector

collector = MetricsCollector(collection_interval=1)
collector.start()

# Your test code here
# collector.record_latency('custom_op', latency_ms, size_bytes)

collector.stop()
metrics = collector.get_summary()
```

### Plugin Development

Create a custom plugin:

```python
from kafka_remote_tester.plugins.base import RemoteStoragePlugin

class MyPlugin(RemoteStoragePlugin):
    def _initialize(self):
        # Setup your storage backend
        pass

    def copy_segment(self, segment, data):
        # Upload logic
        return segment_id

    def fetch_segment(self, segment_id, offset, length):
        # Download logic
        return data

    # Implement other required methods...
```

### Integration with CI/CD

```yaml
# .github/workflows/kafka-test.yml
name: Kafka Plugin Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run Kafka test
        run: |
          kafka-remote-test --quick --duration 60 \
            --output-dir results/ci

      - name: Upload results
        uses: actions/upload-artifact@v2
        with:
          name: test-results
          path: results/
```

## Troubleshooting

### Kafka Connection Issues

**Problem**: Cannot connect to Kafka brokers

**Solutions**:

1. Verify bootstrap servers are correct
2. Check network connectivity: `telnet localhost 9092`
3. Ensure Kafka is running: `kafka-topics.sh --list --bootstrap-server localhost:9092`
4. Check firewall rules

### Out of Memory Errors

**Problem**: Test crashes with OOM errors

**Solutions**:

1. Reduce producer/consumer count
2. Decrease message size
3. Lower messages per second
4. Increase available memory
5. Enable compression in Kafka config

### Slow Performance

**Problem**: Tests run very slowly

**Solutions**:

1. Check Kafka broker CPU/memory
2. Verify network latency
3. Tune producer/consumer configs:
   - Increase `batch.size`
   - Increase `linger.ms`
   - Adjust `max.in.flight.requests`
4. Use faster storage for local segments

### Cost Calculation Issues

**Problem**: Costs seem incorrect

**Solutions**:

1. Verify cloud provider is correct
2. Check custom pricing if provided
3. Review actual cloud bills for accuracy
4. Remember costs are estimates based on test period

### Plugin Errors

**Problem**: Remote storage plugin fails

**Solutions**:

1. Check credentials (environment variables)
2. Verify bucket/container exists
3. Check permissions (read/write/list)
4. Review plugin logs
5. Test cloud storage access separately

## Getting Help

### Documentation

- [API Reference](API_REFERENCE.md)
- [Plugin Development Guide](PLUGIN_DEVELOPMENT.md)
- [Deployment Guide](deployment/DEPLOYMENT.md)
- [Tutorials](tutorials/)

### Support

- GitHub Issues: Report bugs and request features
- Discussions: Ask questions and share experiences
- Email: Contact the KKYBE team

### Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Next Steps

1. **Run your first test**: Use the Quick Start guide
2. **Explore examples**: Check the `examples/` directory
3. **Try the web interface**: Visual testing experience
4. **Develop a plugin**: Create custom storage backends
5. **Optimize costs**: Use insights to reduce cloud spend
6. **Share results**: Help the community with your findings

---

**Happy Testing! 🚀**
