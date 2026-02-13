# 🚀 Get Started in 2 Minutes

The fastest way to try the Kafka Remote Storage Testing Framework.

## Prerequisites

- Python 3.8+
- That's it! No Kafka or cloud services needed for testing.

## Installation

```bash
# 1. Clone the repository
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git
cd KKYBE

# 2. Install dependencies
pip install -r requirements.txt
pip install -e .
```

Done! ✅

## Choose Your Path

### 🎮 Interactive Demo (Recommended)

See the framework in action:

```bash
python demo.py
```

**What it does:**
- Tests local file storage plugin
- Demonstrates metrics collection
- Shows cost calculations for Azure, AWS, GCP
- Validates latency statistics
- Takes ~10 seconds

**Output:**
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

### 🌐 Web Interface

Professional UI for visual testing:

```bash
./start_web.sh
```

Open http://localhost:8080 in your browser.

**Features:**
- Configure tests with a form
- Real-time monitoring
- View test history
- Cost analysis dashboard
- Professional dark theme

### 💻 Command Line

For power users:

```bash
# Show available options
kafka-remote-test --help

# Note: Requires Kafka for actual tests
# Use demo.py for testing without Kafka
```

### 🐍 Python API

For programmatic use:

```python
from kafka_remote_tester import TestRunner, WorkloadConfig

config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-topic',
    duration=300
)

runner = TestRunner(config)
results = runner.run()
```

## What's Next?

### 📚 Learn More

- **[Quick Start Guide](docs/QUICK_START.md)** - 5-minute overview
- **[User Guide](docs/USER_GUIDE.md)** - Complete documentation
- **[Local Testing Guide](LOCAL_TESTING.md)** - Test without Kafka
- **[API Reference](docs/API_REFERENCE.md)** - Full API docs

### 🧪 Try Examples

```bash
# Plugin operations
python examples/simple_test.py

# Compare configurations
python examples/compare_plugins.py
```

### 🔌 Test Plugins

Test the included plugins:

```python
# Local file storage
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin

# Azure Blob Storage
from kafka_remote_plugin.storage.azure_plugin import AzureRemoteStoragePlugin

# AWS S3
from kafka_remote_plugin.storage.s3_plugin import S3RemoteStoragePlugin
```

### 🧪 Run Tests

Validate the installation:

```bash
pytest test/unit/ -v
# Should pass all 29 tests
```

### 🐳 With Docker Kafka

For real Kafka testing:

```bash
# Start Kafka
docker run -d --name kafka \
  -p 9092:9092 \
  apache/kafka:latest

# Run test
kafka-remote-test --quick --duration 60
```

## Common Commands

```bash
# Run demo
python demo.py

# Start web UI
./start_web.sh

# Run unit tests
pytest test/unit/ -v

# Show CLI help
kafka-remote-test --help

# Run with config file
kafka-remote-test --config config/default.yaml
```

## Project Structure

```
KKYBE/
├── demo.py                    ← Start here!
├── start_web.sh              ← Or here for web UI
├── src/kafka_remote_tester/  ← Core framework
├── kafka_remote_plugin/      ← Plugin implementations
├── web_interface/            ← Web UI
├── docs/                     ← Documentation
├── test/                     ← Unit tests
├── config/                   ← Example configs
└── examples/                 ← Usage examples
```

## Help & Support

### Documentation
- [LOCAL_TESTING.md](LOCAL_TESTING.md) - Test without Kafka
- [USER_GUIDE.md](docs/USER_GUIDE.md) - Complete guide
- [API_REFERENCE.md](docs/API_REFERENCE.md) - API docs
- [PLUGIN_DEVELOPMENT.md](docs/PLUGIN_DEVELOPMENT.md) - Create plugins

### Quick Tips

**Problem:** Import errors
**Solution:** `pip install -e .`

**Problem:** Can't connect to Kafka
**Solution:** Use `demo.py` for testing without Kafka

**Problem:** Web UI won't start
**Solution:** Try different port: `cd web_interface && python app.py 8081`

### Team

**KKYBE** - Western University ECE
- Blake Cillis
- Kirill Delyukin
- Yousef Syed
- Khalid Zabalawi
- Eldar Zulic

## Features Highlights

✨ **No Kafka Required** - Test framework with demo.py
✨ **Professional Web UI** - Linear-inspired dark theme
✨ **Multi-Cloud Support** - Azure, AWS, GCP cost estimation
✨ **3 Plugin Implementations** - Local, Azure, S3
✨ **Comprehensive Metrics** - Latency, throughput, costs
✨ **29 Unit Tests** - 100% passing
✨ **Zero Security Issues** - CodeQL verified
✨ **40k+ Words Docs** - Complete documentation

## One-Liner Start

```bash
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git && cd KKYBE && pip install -r requirements.txt && pip install -e . && python demo.py
```

---

**Ready? Run `python demo.py` now!** 🎉
