# Kafka Remote Storage Plugin Testing Framework

A comprehensive Python application for testing and evaluating Kafka remote storage plugins (like LinkedIn's kafka-remote-storage-azure) with focus on performance metrics and cost optimization.

## 🚀 Quick Links

- **[Quick Start Guide](docs/QUICK_START.md)** - Get running in 5 minutes
- **[User Guide](docs/USER_GUIDE.md)** - Comprehensive documentation
- **[API Reference](docs/API_REFERENCE.md)** - Complete API documentation
- **[Plugin Development](docs/PLUGIN_DEVELOPMENT.md)** - Create custom plugins
- **[Web Interface](web_interface/README.md)** - Visual testing interface
- Deployment kkybe.pages.dev - Web Deployment

## ✨ Features

### Core Testing Framework

- ✅ **Plugin Testing**: Modular interface for different RemoteLogStorage implementations
- ✅ **Metrics Collection**: Latency (P50/P95/P99), throughput, operations tracking
- ✅ **Cost Simulation**: Estimate cloud costs (Azure, AWS S3, GCP)
- ✅ **Workload Patterns**: Sequential, random, transactional, mixed
- ✅ **Detailed Reporting**: JSON results with comprehensive analytics

### Remote Storage Plugins

- ✅ **Local File Plugin**: Development/testing without cloud
- ✅ **Azure Blob Plugin**: Production Azure environments
- ✅ **S3 Plugin**: Production AWS environments
- ✅ **Extensible**: Create custom plugins easily

### Professional Web Interface

- ✅ **Dark UI**: Clean, Linear-inspired design
- ✅ **Test Control**: Configure and run tests visually
- ✅ **Real-time Monitoring**: Live test status updates
- ✅ **Test History**: Browse past runs with detailed metrics
- ✅ **Cost Analysis**: View cost breakdowns and projections

## 📦 Installation

```bash
# Clone repository
git clone https://github.com/UWO-ECE-Software-Engineering/KKYBE.git
cd KKYBE

# Install dependencies
pip install -r requirements.txt

# Install package
pip install -e .
```

## 🎯 Quick Start

### Option 1: Web Interface (Easiest)

```bash
cd web_interface
python app.py
# Open http://localhost:8080
```

### Option 2: Command Line

```bash
# Quick test
kafka-remote-test --quick --duration 60

# Custom test
kafka-remote-test \
  --bootstrap-servers localhost:9092 \
  --topic test-topic \
  --duration 300 \
  --producers 5 \
  --consumers 3
```

### Option 3: Python Code

```python
from kafka_remote_tester import TestRunner, WorkloadConfig

config = WorkloadConfig(
    bootstrap_servers=['localhost:9092'],
    topic='test-topic',
    duration=300,
    producer_count=5,
    consumer_count=3
)

runner = TestRunner(config, test_name='my_test')
results = runner.run()
```

## 📊 Example Output

```
TEST RESULTS: production_test
================================================================================

LATENCY METRICS
────────────────
PRODUCE:
  Mean: 12.45 ms | P95: 25.67 ms | P99: 45.12 ms

CONSUME:
  Mean: 8.34 ms | P95: 18.90 ms | P99: 32.45 ms

THROUGHPUT METRICS
──────────────────
PRODUCE: 500 ops/s | 1.02 MB/s
CONSUME: 495 ops/s | 1.01 MB/s

REMOTE STORAGE METRICS
──────────────────────
Segment Copies: 45 | Fetches: 12 | Cache Hit Rate: 93.28%

COST BREAKDOWN
──────────────
Storage: $0.0184 | Requests: $0.0035 | Transfer: $0.0435
TOTAL: $0.0654 | Monthly Projection: $56.38
```

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Test Configuration                       │
│          (YAML, CLI, or Programmatic API)                   │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
┌───────▼──────┐ ┌──▼────────┐ ┌─▼────────────┐
│   Workload   │ │  Metrics  │ │ Cost         │
│  Generators  │ │ Collector │ │ Calculator   │
│              │ │           │ │              │
│ • Producers  │ │ • Latency │ │ • Storage    │
│ • Consumers  │ │ • Through │ │ • Requests   │
│ • Patterns   │ │ • Remote  │ │ • Transfer   │
└──────┬───────┘ └─────┬─────┘ └──────┬───────┘
       │               │                │
       └───────────────┼────────────────┘
                       │
              ┌────────▼─────────┐
              │  Plugin Adapter  │
              │                  │
              │ • Local File     │
              │ • Azure Blob     │
              │ • AWS S3         │
              │ • Custom...      │
              └────────┬─────────┘
                       │
              ┌────────▼─────────┐
              │  Test Results    │
              │                  │
              │ • JSON Reports   │
              │ • Metrics Data   │
              │ • Cost Analysis  │
              └──────────────────┘
```

## 📚 Documentation

- **[Quick Start](docs/QUICK_START.md)** - 5-minute guide
- **[User Guide](docs/USER_GUIDE.md)** - Complete documentation
- **[API Reference](docs/API_REFERENCE.md)** - API details
- **[Plugin Development](docs/PLUGIN_DEVELOPMENT.md)** - Create plugins
- **[Web Interface Guide](web_interface/README.md)** - UI documentation

## 🧪 Testing

```bash
# Run unit tests
pytest test/unit/ -v

# Run with coverage
pytest test/unit/ --cov=src --cov-report=html

# Test CLI
kafka-remote-test --version
```

## 🤝 Contributing

This is a capstone project for SE 4450 at Western University.

### Team KKYBE

- Blake Cillis
- Kirill Delyukin
- Yousef Syed
- Khalid Zabalawi
- Eldar Zulic

## 📄 License

MIT License

## 🙏 Acknowledgments

- Inspired by LinkedIn's kafka-remote-storage-azure
- Apache Kafka KIP-405 (Tiered Storage)
- Western University ECE Software Engineering program
