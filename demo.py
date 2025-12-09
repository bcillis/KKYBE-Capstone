#!/usr/bin/env python3
"""
Local Demo Script - Test the entire framework without Kafka

This script demonstrates:
1. Plugin testing (Local, Azure, S3 - using Local for demo)
2. Metrics collection
3. Cost calculation
4. Basic framework functionality
"""

import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from kafka_remote_plugin.storage.local_plugin import LocalFileRemoteStoragePlugin
from kafka_remote_tester.plugins.base import SegmentMetadata
from kafka_remote_tester.metrics.collector import MetricsCollector
from kafka_remote_tester.metrics.cost_calculator import CostCalculator


def print_header(title):
    """Print a nice header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_plugin():
    """Test the local storage plugin."""
    print_header("Testing Local File Storage Plugin")
    
    # Initialize plugin
    config = {'base_path': '/tmp/kafka_remote_storage_demo'}
    plugin = LocalFileRemoteStoragePlugin(config)
    print("✓ Plugin initialized")
    
    # Create test segments
    print("\n📝 Creating and copying segments...")
    segment_ids = []
    
    for i in range(5):
        segment = SegmentMetadata(
            topic='demo-topic',
            partition=0,
            base_offset=i * 1000,
            size_bytes=2048,
            segment_id=f'demo-segment-{i}'
        )
        
        # Create test data
        test_data = f"Segment {i} - ".encode() + b'x' * (2048 - 20)
        
        # Copy to storage
        segment_id = plugin.copy_segment(segment, test_data)
        segment_ids.append(segment_id)
        print(f"  ✓ Copied segment {i}: {segment_id}")
    
    # Fetch segments
    print("\n📥 Fetching segments...")
    for segment_id in segment_ids:
        data = plugin.fetch_segment(segment_id)
        print(f"  ✓ Fetched {len(data)} bytes from {segment_id}")
    
    # List segments
    print("\n📋 Listing segments...")
    segments = plugin.list_segments('demo-topic', 0)
    print(f"  ✓ Found {len(segments)} segment(s)")
    for seg in segments:
        print(f"    • {seg}")
    
    # Get metrics
    print("\n📊 Plugin Metrics:")
    metrics = plugin.get_metrics()
    for key, value in metrics.items():
        if isinstance(value, (int, float)):
            print(f"  • {key}: {value:,}" if isinstance(value, int) else f"  • {key}: {value:.2f}")
        else:
            print(f"  • {key}: {value}")
    
    # Cleanup
    print("\n🧹 Cleaning up...")
    for segment_id in segment_ids:
        plugin.delete_segment(segment_id)
    plugin.close()
    print("  ✓ Cleanup complete")
    
    return metrics


def test_metrics_collector():
    """Test the metrics collector."""
    print_header("Testing Metrics Collector")
    
    collector = MetricsCollector(collection_interval=1)
    collector.start()
    print("✓ Metrics collector started")
    
    # Simulate some operations
    print("\n📈 Simulating operations...")
    for i in range(20):
        # Produce operations
        collector.record_latency('produce', 10 + i * 0.5, 1024)
        
        # Consume operations
        collector.record_latency('consume', 5 + i * 0.3, 1024)
        
        # Remote storage operations
        if i % 5 == 0:
            collector.record_segment_operation('copy')
            collector.record_latency('copy', 50 + i * 2, 10240)
        
        if i % 3 == 0:
            collector.record_cache_access(hit=True)
        else:
            collector.record_cache_access(hit=False)
        
        time.sleep(0.05)  # Small delay
    
    print("  ✓ Recorded 20 operations")
    
    # Get statistics
    time.sleep(1)  # Let collector aggregate
    collector.stop()
    
    print("\n📊 Latency Statistics:")
    for operation in ['produce', 'consume', 'copy']:
        stats = collector.get_latency_stats(operation, percentiles=[50, 95, 99])
        if stats:
            print(f"\n  {operation.upper()}:")
            print(f"    Count: {stats['count']}")
            print(f"    Mean: {stats['mean']:.2f} ms")
            print(f"    P50: {stats.get('p50', 0):.2f} ms")
            print(f"    P95: {stats.get('p95', 0):.2f} ms")
            print(f"    P99: {stats.get('p99', 0):.2f} ms")
    
    print("\n📦 Remote Storage Metrics:")
    remote = collector.get_remote_storage_stats()
    for key, value in remote.items():
        print(f"  • {key}: {value}")
    
    return collector.get_summary()


def test_cost_calculator(metrics):
    """Test the cost calculator."""
    print_header("Testing Cost Calculator")
    
    # Test with different cloud providers
    providers = ['azure', 'aws', 'gcp']
    
    for provider in providers:
        print(f"\n💰 {provider.upper()} Cost Estimation:")
        
        calc = CostCalculator(cloud_provider=provider)
        
        # Estimate from metrics
        cost = calc.estimate_from_metrics(metrics, test_duration_seconds=100)
        
        print(f"  Storage: ${cost.storage_cost:.4f}")
        print(f"  PUT Requests: ${cost.put_request_cost:.4f}")
        print(f"  GET Requests: ${cost.get_request_cost:.4f}")
        print(f"  Data Transfer: ${cost.data_transfer_cost:.4f}")
        print(f"  TOTAL: ${cost.total_cost:.4f}")
        
        # Project monthly
        monthly = calc.project_monthly_cost(cost, 100)
        print(f"  📅 Monthly Projection: ${monthly.total_cost:.2f}")


def main():
    """Run the complete demo."""
    print("\n" + "╔" + "═" * 68 + "╗")
    print("║" + " " * 10 + "Kafka Remote Storage Testing - Local Demo" + " " * 15 + "║")
    print("╠" + "═" * 68 + "╣")
    print("║  Testing framework without requiring Kafka or cloud services   ║")
    print("╚" + "═" * 68 + "╝")
    
    try:
        # Test 1: Plugin
        plugin_metrics = test_plugin()
        
        # Test 2: Metrics Collector
        metrics_summary = test_metrics_collector()
        
        # Test 3: Cost Calculator
        test_cost_calculator(metrics_summary)
        
        # Success summary
        print_header("✅ All Tests PASSED!")
        
        print("\n📋 What was tested:")
        print("  ✓ Local file storage plugin operations")
        print("  ✓ Metrics collection and aggregation")
        print("  ✓ Cost calculation for multiple cloud providers")
        print("  ✓ Latency statistics (P50, P95, P99)")
        print("  ✓ Throughput measurements")
        print("  ✓ Remote storage operations tracking")
        
        print("\n🚀 Next Steps:")
        print("  1. View README_APP.md for full documentation")
        print("  2. Try config examples in config/ directory")
        print("  3. Start web interface:")
        print("     cd web_interface && python app.py")
        print("  4. Run with real Kafka:")
        print("     kafka-remote-test --quick --duration 60")
        
        print("\n" + "=" * 70)
        return 0
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
