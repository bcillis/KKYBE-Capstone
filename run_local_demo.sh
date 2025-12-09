#!/bin/bash
# Local demo script - runs complete system with mock Kafka

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  Kafka Remote Storage Testing - Local Demo              ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  This script will:                                       ║"
echo "║  1. Set up a mock Kafka environment                      ║"
echo "║  2. Run a quick test with the framework                  ║"
echo "║  3. Start the web interface                              ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+' | head -1)
echo "✓ Python version: $PYTHON_VERSION"

# Check if running from correct directory
if [ ! -f "setup.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Install dependencies if needed
echo ""
echo "📦 Checking dependencies..."
if ! python3 -c "import kafka" 2>/dev/null; then
    echo "Installing dependencies..."
    pip install -q -r requirements.txt
    pip install -q -e .
fi
echo "✓ Dependencies installed"

# Create necessary directories
echo ""
echo "📁 Setting up directories..."
mkdir -p results/demo
mkdir -p /tmp/kafka_remote_storage_demo
echo "✓ Directories created"

# Run a quick test with local plugin (no Kafka needed)
echo ""
echo "🧪 Running quick demo test..."
echo ""
python3 - << 'EOF'
import sys
import time
from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin
from kafka_remote_tester.plugins.base import SegmentMetadata

print("=" * 60)
print("Testing Local File Storage Plugin")
print("=" * 60)

# Initialize plugin
config = {'base_path': '/tmp/kafka_remote_storage_demo'}
plugin = LocalFileRemoteStoragePlugin(config)

# Test segment operations
print("\n1. Creating test segment...")
segment = SegmentMetadata(
    topic='demo-topic',
    partition=0,
    base_offset=0,
    size_bytes=1024,
    segment_id='demo-segment-0'
)

# Copy test data
test_data = b'x' * 1024
print("2. Copying segment to storage...")
segment_id = plugin.copy_segment(segment, test_data)
print(f"   ✓ Segment ID: {segment_id}")

# Fetch it back
print("3. Fetching segment from storage...")
fetched_data = plugin.fetch_segment(segment_id)
print(f"   ✓ Fetched {len(fetched_data)} bytes")

# List segments
print("4. Listing segments...")
segments = plugin.list_segments('demo-topic', 0)
print(f"   ✓ Found {len(segments)} segment(s)")

# Get metrics
print("\n5. Plugin Metrics:")
metrics = plugin.get_metrics()
for key, value in metrics.items():
    print(f"   • {key}: {value}")

# Cleanup
print("\n6. Cleaning up...")
plugin.delete_segment(segment_id)
plugin.close()
print("   ✓ Cleanup complete")

print("\n" + "=" * 60)
print("✅ Local plugin test PASSED")
print("=" * 60)
EOF

if [ $? -ne 0 ]; then
    echo "❌ Demo test failed"
    exit 1
fi

# Show web interface info
echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║  Demo Test Complete! ✓                                   ║"
echo "╠══════════════════════════════════════════════════════════╣"
echo "║  To start the web interface:                             ║"
echo "║                                                           ║"
echo "║    cd web_interface                                      ║"
echo "║    python3 app.py                                        ║"
echo "║                                                           ║"
echo "║  Then open: http://localhost:8080                        ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "📚 See README_APP.md for more usage examples"
echo ""
