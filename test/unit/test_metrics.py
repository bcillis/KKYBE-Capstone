"""Tests for metrics collection."""

import pytest
import time
from kafka_remote_tester.metrics.collector import MetricsCollector, LatencyMetric


def test_metrics_collector_init():
    """Test MetricsCollector initialization."""
    collector = MetricsCollector(collection_interval=5)
    
    assert collector.collection_interval == 5
    assert len(collector.latencies) == 0
    assert collector.segment_copies == 0
    assert collector.cache_hits == 0


def test_record_latency():
    """Test recording latency metrics."""
    collector = MetricsCollector()
    
    collector.record_latency("produce", 10.5, 1024)
    collector.record_latency("consume", 5.2, 2048)
    
    assert len(collector.latencies) == 2
    assert collector.latencies[0].operation == "produce"
    assert collector.latencies[0].latency_ms == 10.5
    assert collector.latencies[0].size_bytes == 1024
    assert collector.latencies[1].operation == "consume"


def test_record_segment_operations():
    """Test recording segment operations."""
    collector = MetricsCollector()
    
    collector.record_segment_operation("copy")
    collector.record_segment_operation("copy")
    collector.record_segment_operation("fetch")
    collector.record_segment_operation("delete")
    
    assert collector.segment_copies == 2
    assert collector.segment_fetches == 1
    assert collector.segment_deletes == 1


def test_record_cache_access():
    """Test recording cache hits and misses."""
    collector = MetricsCollector()
    
    collector.record_cache_access(hit=True)
    collector.record_cache_access(hit=True)
    collector.record_cache_access(hit=False)
    
    assert collector.cache_hits == 2
    assert collector.cache_misses == 1


def test_get_latency_stats():
    """Test latency statistics calculation."""
    collector = MetricsCollector()
    
    # Add some test data
    for i in range(10):
        collector.record_latency("produce", float(i + 1), 1024)
    
    stats = collector.get_latency_stats("produce", percentiles=[50, 95])
    
    assert stats['count'] == 10
    assert stats['min'] == 1.0
    assert stats['max'] == 10.0
    assert 'p50' in stats
    assert 'p95' in stats
    assert stats['mean'] == pytest.approx(5.5, rel=0.01)


def test_get_latency_stats_filtered():
    """Test latency statistics with operation filter."""
    collector = MetricsCollector()
    
    collector.record_latency("produce", 10.0, 1024)
    collector.record_latency("produce", 20.0, 1024)
    collector.record_latency("consume", 5.0, 1024)
    
    produce_stats = collector.get_latency_stats("produce")
    consume_stats = collector.get_latency_stats("consume")
    
    assert produce_stats['count'] == 2
    assert consume_stats['count'] == 1
    assert produce_stats['mean'] == 15.0
    assert consume_stats['mean'] == 5.0


def test_get_remote_storage_stats():
    """Test remote storage statistics."""
    collector = MetricsCollector()
    
    collector.record_segment_operation("copy")
    collector.record_segment_operation("fetch")
    collector.record_cache_access(hit=True)
    collector.record_cache_access(hit=True)
    collector.record_cache_access(hit=False)
    
    stats = collector.get_remote_storage_stats()
    
    assert stats['segment_copies'] == 1
    assert stats['segment_fetches'] == 1
    assert stats['cache_hits'] == 2
    assert stats['cache_misses'] == 1
    assert stats['cache_hit_rate_percent'] == pytest.approx(66.67, rel=0.01)


def test_get_summary():
    """Test getting complete metrics summary."""
    collector = MetricsCollector()
    
    collector.record_latency("produce", 10.0, 1024)
    collector.record_segment_operation("copy")
    
    summary = collector.get_summary()
    
    assert 'latency' in summary
    assert 'throughput' in summary
    assert 'remote_storage' in summary
    assert 'produce' in summary['latency']
