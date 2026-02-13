# Local Testing Guide

This guide shows you how to run and test the entire Kafka Remote Storage Testing Framework locally without needing Kafka or cloud services.

## Quick Start (No Kafka Required)

### Option 1: Run the Demo Script (Recommended)

The easiest way to test everything:

```bash
# From project root
python demo.py
```

This will test:
- ✅ Local file storage plugin
- ✅ Metrics collection
- ✅ Cost calculation for Azure, AWS, and GCP
- ✅ Latency statistics
- ✅ All core framework features

**Expected output:**
```
✅ All Tests PASSED!

What was tested:
  ✓ Local file storage plugin operations
  ✓ Metrics collection and aggregation
  ✓ Cost calculation for multiple cloud providers
  ✓ Latency statistics (P50, P95, P99)
  ✓ Throughput measurements
  ✓ Remote storage operations tracking
```

### Option 2: Run the Web Interface

Start the professional web UI:

```bash
# Option A: Using the start script
./start_web.sh

# Option B: Manual start
cd web_interface
python3 app.py
```

Then open your browser to: **http://localhost:8080**

You can configure and run tests through the web UI without Kafka by using the Local File Plugin.

### Option 3: Run the Bash Demo

For a complete walkthrough:

```bash
./run_local_demo.sh
```

## Testing Individual Components

### 1. Test Plugin Operations

```python
python3 << 'EOF'
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin
from kafka_remote_tester.plugins.base import SegmentMetadata

# Initialize
plugin = LocalFileRemoteStoragePlugin({'base_path': '/tmp/test'})

# Create segment
segment = SegmentMetadata(
    topic='test',
    partition=0,
    base_offset=0,
    size_bytes=1024,
    segment_id='test'
)

# Copy
segment_id = plugin.copy_segment(segment, b'test data' * 100)
print(f"Copied: {segment_id}")

# Fetch
data = plugin.fetch_segment(segment_id)
print(f"Fetched: {len(data)} bytes")

# Metrics
print(plugin.get_metrics())

# Cleanup
plugin.delete_segment(segment_id)
plugin.close()
EOF
```

### 2. Test Metrics Collection

```python
python3 << 'EOF'
from kafka_remote_tester.metrics.collector import MetricsCollector
import time

collector = MetricsCollector()
collector.start()

# Record some operations
for i in range(10):
    collector.record_latency('produce', 10 + i, 1024)
    collector.record_latency('consume', 5 + i, 1024)

time.sleep(1)
collector.stop()

# Get stats
print(collector.get_latency_stats('produce', [50, 95, 99]))
print(collector.get_remote_storage_stats())
EOF
```

### 3. Test Cost Calculator

```python
python3 << 'EOF'
from kafka_remote_tester.metrics.cost_calculator import CostCalculator

# Azure costs
calc = CostCalculator('azure')
cost = calc.calculate_total_cost(
    storage_bytes=100 * 1024**3,  # 100 GB
    put_count=10000,
    get_count=50000,
    list_count=1000,
    data_transfer_bytes=50 * 1024**3  # 50 GB
)

print(f"Total: ${cost.total_cost:.4f}")
print(f"Storage: ${cost.storage_cost:.4f}")
print(f"Requests: ${cost.put_request_cost + cost.get_request_cost:.4f}")
EOF
```

### 4. Test CLI

```bash
# Show help
kafka-remote-test --help

# Show version
kafka-remote-test --version

# Note: Running actual tests requires Kafka
# Use demo.py instead for local testing
```

## Unit Tests

Run the complete test suite:

```bash
# All tests
pytest test/unit/ -v

# With coverage
pytest test/unit/ --cov=src --cov-report=html

# Specific test file
pytest test/unit/test_config.py -v

# Specific test
pytest test/unit/test_metrics.py::test_record_latency -v
```

**Expected result:** 29 tests should pass

## Web Interface Testing

1. Start the web server:
   ```bash
   ./start_web.sh
   ```

2. Open browser to http://localhost:8080

3. Test features:
   - ✅ Configure a test
   - ✅ View the form validation
   - ✅ Navigate to Test History
   - ✅ Check responsive design (resize browser)

**Note:** To run actual tests through the web UI, you'll need Kafka running. For local testing without Kafka, use the demo script instead.

## Mock Kafka Setup (Optional)

If you want to test with a real Kafka instance locally:

### Using Docker

```bash
# Start Kafka with KRaft (no Zookeeper needed)
docker run -d --name kafka \
  -p 9092:9092 \
  -e KAFKA_NODE_ID=1 \
  -e KAFKA_PROCESS_ROLES='broker,controller' \
  -e KAFKA_CONTROLLER_QUORUM_VOTERS='1@localhost:9093' \
  -e KAFKA_LISTENERS='PLAINTEXT://0.0.0.0:9092,CONTROLLER://0.0.0.0:9093' \
  -e KAFKA_ADVERTISED_LISTENERS='PLAINTEXT://localhost:9092' \
  apache/kafka:latest

# Wait a few seconds for Kafka to start
sleep 10

# Create a test topic
docker exec kafka \
  /opt/kafka/bin/kafka-topics.sh --create \
  --bootstrap-server localhost:9092 \
  --topic test-tiered-storage \
  --partitions 3 \
  --replication-factor 1

# Now you can run real tests
kafka-remote-test --quick --duration 30
```

### Stop Kafka

```bash
docker stop kafka
docker rm kafka
```

## Example: Complete Local Test Flow

```bash
# 1. Clone and setup
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git
cd KKYBE

# 2. Install dependencies
pip install -r requirements.txt
pip install -e .

# 3. Run demo (no Kafka needed)
python demo.py

# 4. Run unit tests
pytest test/unit/ -v

# 5. Start web interface
./start_web.sh
# Open http://localhost:8080 in browser

# 6. (Optional) Test with real Kafka
# Start Kafka with Docker (see above)
kafka-remote-test --quick --duration 30
```

## Troubleshooting

### Demo Script Fails

**Problem:** `ImportError: No module named 'kafka'`

**Solution:**
```bash
pip install -r requirements.txt
pip install -e .
```

### Unit Tests Fail

**Problem:** `pytest: command not found`

**Solution:**
```bash
pip install pytest pytest-cov pytest-mock
```

### Web Interface Won't Start

**Problem:** `Port 8080 already in use`

**Solution:**
```bash
# Use different port
cd web_interface
python3 app.py 8081
```

### Permission Denied on Scripts

**Problem:** `Permission denied: ./start_web.sh`

**Solution:**
```bash
chmod +x start_web.sh run_local_demo.sh
```

## File Locations

After running local tests, you'll find:

```
/tmp/kafka_remote_storage_demo/  # Plugin test data
results/demo/                     # Test results (if running with Kafka)
web_interface/test_history.json  # Web UI test history
```

## Clean Up

Remove temporary files:

```bash
# Remove demo data
rm -rf /tmp/kafka_remote_storage_demo

# Remove test results
rm -rf results/

# Remove web history
rm -f web_interface/test_history.json
```

## Performance Tips

For faster local testing:

1. **Use Local Plugin**: No network latency
2. **Short Duration**: Use 30-60 seconds for quick tests
3. **Fewer Producers/Consumers**: 2-3 each is sufficient
4. **Small Messages**: 1KB is fine for testing
5. **Lower Rate**: 100 msg/sec is plenty for validation

## What Gets Tested Locally

✅ **Without Kafka:**
- Plugin operations (copy, fetch, delete, list)
- Metrics collection and aggregation
- Cost calculations for all cloud providers
- Latency statistics (P50, P95, P99)
- Web interface UI (forms, navigation)
- CLI help and options

❌ **Requires Kafka:**
- Actual producer/consumer workloads
- Real Kafka integration
- End-to-end latency measurements
- Broker interaction

## Next Steps

After local testing:

1. **Deploy Kafka**: Use Docker or local installation
2. **Run Real Tests**: Test with actual workloads
3. **Try Cloud Plugins**: Configure Azure or S3
4. **Compare Results**: Run multiple configurations
5. **Optimize Costs**: Use insights from cost analysis

## Support

If you encounter issues:

1. Check [USER_GUIDE.md](docs/USER_GUIDE.md)
2. Review [API_REFERENCE.md](docs/API_REFERENCE.md)
3. Run `python demo.py` to verify setup
4. Check GitHub Issues

---

**Ready to test!** 🚀

Run `python demo.py` to get started.
