# Kafka Remote Storage Plugin Testing Framework

A production-ready testing framework for evaluating Kafka tiered storage plugins with performance metrics and cloud cost analysis.

## Overview

This framework enables testing of Kafka RemoteLogStorage implementations (such as LinkedIn's kafka-remote-storage-azure) by measuring latency, throughput, and estimating cloud costs across Azure, AWS, and GCP.

## Core Components

**Metrics Collection**
- Latency percentiles (P50, P95, P99) for produce, consume, and remote storage operations
- Throughput tracking (operations per second, bytes per second)
- Remote storage operation counters (segment copies, fetches, deletes)
- Cache hit rate monitoring

**Cost Calculator**
- Multi-cloud pricing models (Azure Blob Storage, AWS S3, GCP Cloud Storage)
- Storage costs, request costs (PUT/GET/LIST), and data transfer costs
- Monthly cost projections based on test workload patterns

**Workload Generators**
- Sequential: ordered writes for testing tiered storage archival
- Random: simulates random access patterns and cache behavior
- Transactional: tests exactly-once semantics with Kafka transactions
- Mixed: combines producers and consumers with random seeks

**Plugin Architecture**
- Extensible interface for testing arbitrary RemoteLogStorage implementations
- Included implementations: Local file storage, Azure Blob Storage, AWS S3
- Metrics collection per plugin (latency, bytes transferred, operation counts)

## Interfaces

**CLI**: Command-line tool with workload configuration options
```bash
kafka-remote-test --bootstrap-servers localhost:9092 --topic test-topic \
  --duration 300 --producers 5 --consumers 3 --workload-type random
```

**Python API**: Programmatic access for integration and automation
```python
from kafka_remote_tester import TestRunner, WorkloadConfig

config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-topic',
    duration=300,
    producer_count=5,
    consumer_count=3,
    message_size=2048,
    messages_per_second=1000
)

runner = TestRunner(config, test_name='cost_optimization_test')
results = runner.run()
```

**Web Interface**: Professional dark UI for test configuration and monitoring
- Test configuration form with validation
- Real-time test status monitoring
- Historical test viewer with metrics breakdown
- Cost analysis dashboard
- Integrated documentation viewer

![Documentation Page](https://github.com/user-attachments/assets/835aed13-f218-4f9a-a9c2-f947da26f140)

## Plugin Implementations

**LocalFileRemoteStoragePlugin**: Development and testing without cloud dependencies. Stores segments on local filesystem with configurable base path.

**AzureRemoteStoragePlugin**: Production Azure Blob Storage implementation. Compatible with LinkedIn's kafka-remote-storage-azure approach using hierarchical storage structure.

**S3RemoteStoragePlugin**: AWS S3 implementation with range read support for efficient partial segment fetches.

## Testing

The framework can be tested locally without Kafka using the included demo script:
```bash
python demo.py  # Tests plugins, metrics collection, and cost calculations
pytest test/unit/ -v  # 29 unit tests, all passing
```

Web interface available at:
```bash
cd web_interface && python app.py
# Navigate to http://localhost:8080
```

## Documentation

Complete documentation integrated into web interface:
- Quick Start Guide: 5-minute setup
- User Guide: comprehensive usage instructions
- API Reference: all classes and methods
- Plugin Development: guide for creating custom plugins
- Local Testing: running without Kafka

## Use Cases

- Evaluate performance of different RemoteLogStorage implementations
- Estimate cloud storage costs before production deployment
- Compare tiered storage configurations (retention policies, cache sizes)
- Benchmark plugin performance under various workload patterns
- Test custom RemoteLogStorage implementations
