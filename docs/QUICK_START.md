# Quick Start Guide

Get up and running with Kafka Remote Storage Testing in 5 minutes!

## Prerequisites

- Python 3.8+
- Running Kafka cluster (or use Docker)
- 5 minutes ⏱️

## Installation

```bash
# Clone repository
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git
cd KKYBE

# Install
pip install -r requirements.txt
pip install -e .
```

## Option 1: Use the Web Interface (Easiest) 🌐

```bash
# Start web server
cd web_interface
python app.py

# Open http://localhost:8080 in your browser
# Configure and run tests through the UI
```

## Option 2: Use the CLI 💻

### Run a Quick Test

```bash
kafka-remote-test --quick --duration 60
```

This runs a 1-minute test with default settings.

### Run a Custom Test

```bash
kafka-remote-test \
  --bootstrap-servers localhost:9092 \
  --topic test-topic \
  --duration 300 \
  --producers 3 \
  --consumers 2 \
  --message-size 1024 \
  --messages-per-second 500
```

## Option 3: Use Python Code 🐍

Create `my_test.py`:

```python
from kafka_remote_tester import TestRunner, WorkloadConfig

# Configure
config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-topic',
    duration=60,
    producer_count=2,
    consumer_count=2
)

# Run
runner = TestRunner(config, test_name='my_first_test')
results = runner.run()
```

Run it:
```bash
python my_test.py
```

## Understanding Results

You'll see output like:

```
TEST RESULTS: my_first_test
================================================================================

LATENCY METRICS
────────────────
PRODUCE:
  Mean: 12.45 ms
  P95: 25.67 ms
  P99: 45.12 ms

THROUGHPUT METRICS
──────────────────
PRODUCE:
  Ops/sec: 500.00
  MB/sec: 0.49

COST BREAKDOWN
──────────────
TOTAL COST: $0.0654
Projected Monthly Cost: $56.38
```

## Testing a Remote Plugin

```python
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin
from kafka_remote_tester.plugins.base import SegmentMetadata

# Initialize plugin
plugin = LocalFileRemoteStoragePlugin({'base_path': '/tmp/kafka_test'})

# Test copy
segment = SegmentMetadata(
    topic='test-topic',
    partition=0,
    base_offset=0,
    size_bytes=1024,
    segment_id='test'
)

segment_id = plugin.copy_segment(segment, b'x' * 1024)

# Test fetch
data = plugin.fetch_segment(segment_id)

# Get metrics
print(plugin.get_metrics())
```

## Next Steps

1. ✅ You've run your first test!
2. 📚 Read the [User Guide](USER_GUIDE.md) for detailed documentation
3. 🔌 Explore [Plugin Development](PLUGIN_DEVELOPMENT.md) to create custom plugins
4. 💡 Check out [examples/](../examples/) for more usage patterns
5. 🌐 Use the web interface for visual testing

## Troubleshooting

### Can't connect to Kafka?

```bash
# Check if Kafka is running
telnet localhost 9092

# Or start Kafka with Docker
docker run -d --name kafka \
  -p 9092:9092 \
  apache/kafka:latest
```

### Import errors?

```bash
# Make sure you installed the package
pip install -e .

# Verify installation
kafka-remote-test --version
```

## Need Help?

- 📖 [User Guide](USER_GUIDE.md)
- 🔧 [API Reference](API_REFERENCE.md)
- 💬 GitHub Issues
- 📧 Contact KKYBE team

---

**Happy Testing! 🚀**
