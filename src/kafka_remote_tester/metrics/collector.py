"""Metrics collection and aggregation."""

import time
import threading
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import statistics


@dataclass
class LatencyMetric:
    """Individual latency measurement."""
    timestamp: float
    operation: str  # produce, consume, fetch, copy, delete
    latency_ms: float
    size_bytes: int = 0


@dataclass
class ThroughputMetric:
    """Throughput measurement over a time window."""
    timestamp: float
    operation: str
    count: int
    bytes: int
    duration_seconds: float


class MetricsCollector:
    """Collects and aggregates performance metrics."""
    
    def __init__(self, collection_interval: int = 5):
        self.collection_interval = collection_interval
        self.latencies: List[LatencyMetric] = []
        self.throughput_windows: List[ThroughputMetric] = []
        
        # Counters for current window
        self._current_window_start = time.time()
        self._operation_counts: Dict[str, int] = defaultdict(int)
        self._operation_bytes: Dict[str, int] = defaultdict(int)
        
        # Remote storage specific metrics
        self.segment_copies = 0
        self.segment_fetches = 0
        self.segment_deletes = 0
        self.cache_hits = 0
        self.cache_misses = 0
        
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
    
    def start(self):
        """Start metrics collection."""
        self._running = True
        self._thread = threading.Thread(target=self._collection_loop, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop metrics collection."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
    
    def record_latency(self, operation: str, latency_ms: float, size_bytes: int = 0):
        """Record a latency measurement."""
        with self._lock:
            metric = LatencyMetric(
                timestamp=time.time(),
                operation=operation,
                latency_ms=latency_ms,
                size_bytes=size_bytes
            )
            self.latencies.append(metric)
            
            # Update throughput counters
            self._operation_counts[operation] += 1
            self._operation_bytes[operation] += size_bytes
    
    def record_segment_operation(self, operation: str):
        """Record remote storage segment operations."""
        with self._lock:
            if operation == "copy":
                self.segment_copies += 1
            elif operation == "fetch":
                self.segment_fetches += 1
            elif operation == "delete":
                self.segment_deletes += 1
    
    def record_cache_access(self, hit: bool):
        """Record cache hit or miss."""
        with self._lock:
            if hit:
                self.cache_hits += 1
            else:
                self.cache_misses += 1
    
    def _collection_loop(self):
        """Background thread to aggregate metrics at intervals."""
        while self._running:
            time.sleep(self.collection_interval)
            self._aggregate_window()
    
    def _aggregate_window(self):
        """Aggregate metrics for the current time window."""
        with self._lock:
            current_time = time.time()
            duration = current_time - self._current_window_start
            
            # Create throughput metrics for each operation
            for operation, count in self._operation_counts.items():
                if count > 0:
                    metric = ThroughputMetric(
                        timestamp=current_time,
                        operation=operation,
                        count=count,
                        bytes=self._operation_bytes[operation],
                        duration_seconds=duration
                    )
                    self.throughput_windows.append(metric)
            
            # Reset counters
            self._current_window_start = current_time
            self._operation_counts.clear()
            self._operation_bytes.clear()
    
    def get_latency_stats(self, operation: Optional[str] = None, percentiles: List[int] = None) -> Dict[str, Any]:
        """Calculate latency statistics."""
        if percentiles is None:
            percentiles = [50, 95, 99]
        
        with self._lock:
            # Filter latencies by operation if specified
            latencies = self.latencies
            if operation:
                latencies = [m for m in latencies if m.operation == operation]
            
            if not latencies:
                return {}
            
            values = [m.latency_ms for m in latencies]
            
            stats = {
                'count': len(values),
                'mean': statistics.mean(values),
                'median': statistics.median(values),
                'min': min(values),
                'max': max(values),
                'stdev': statistics.stdev(values) if len(values) > 1 else 0
            }
            
            # Calculate percentiles
            sorted_values = sorted(values)
            for p in percentiles:
                idx = int(len(sorted_values) * p / 100)
                stats[f'p{p}'] = sorted_values[min(idx, len(sorted_values) - 1)]
            
            return stats
    
    def get_throughput_stats(self, operation: Optional[str] = None) -> Dict[str, Any]:
        """Calculate throughput statistics."""
        with self._lock:
            windows = self.throughput_windows
            if operation:
                windows = [w for w in windows if w.operation == operation]
            
            if not windows:
                return {}
            
            # Calculate average throughput
            total_count = sum(w.count for w in windows)
            total_bytes = sum(w.bytes for w in windows)
            total_duration = sum(w.duration_seconds for w in windows)
            
            return {
                'total_operations': total_count,
                'total_bytes': total_bytes,
                'avg_ops_per_second': total_count / total_duration if total_duration > 0 else 0,
                'avg_bytes_per_second': total_bytes / total_duration if total_duration > 0 else 0,
                'avg_mb_per_second': (total_bytes / total_duration / 1024 / 1024) if total_duration > 0 else 0
            }
    
    def get_remote_storage_stats(self) -> Dict[str, Any]:
        """Get remote storage specific metrics."""
        with self._lock:
            total_cache_access = self.cache_hits + self.cache_misses
            cache_hit_rate = (self.cache_hits / total_cache_access * 100) if total_cache_access > 0 else 0
            
            return {
                'segment_copies': self.segment_copies,
                'segment_fetches': self.segment_fetches,
                'segment_deletes': self.segment_deletes,
                'cache_hits': self.cache_hits,
                'cache_misses': self.cache_misses,
                'cache_hit_rate_percent': cache_hit_rate
            }
    
    def get_summary(self) -> Dict[str, Any]:
        """Get complete metrics summary."""
        return {
            'latency': {
                'produce': self.get_latency_stats('produce'),
                'consume': self.get_latency_stats('consume'),
                'fetch': self.get_latency_stats('fetch'),
                'copy': self.get_latency_stats('copy'),
                'delete': self.get_latency_stats('delete')
            },
            'throughput': {
                'produce': self.get_throughput_stats('produce'),
                'consume': self.get_throughput_stats('consume')
            },
            'remote_storage': self.get_remote_storage_stats()
        }
