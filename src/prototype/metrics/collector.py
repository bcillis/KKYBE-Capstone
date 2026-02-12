"""
Source of Truth MetricsCollector: consumer-boundary fetch latency and run metadata.

Measurement happens outside Kafka and the storage plugin to reflect true user-visible latency.
"""

import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from prototype.metrics.run_record import compute_latency_summary

# Default percentiles for fetch_latency
DEFAULT_PERCENTILES = [50, 95, 99]


class MetricsCollector:
    """
    Collects performance and ground-truth metrics for a single run.
    - Fetch latency: t1 before poll(), t2 after records returned → latency = t2 - t1 (p50, p95, p99).
    - Total bytes produced/consumed.
    - Run metadata: run_id (UUID), layout_type, run_start_time, run_end_time.
    """

    def __init__(
        self,
        run_id: Optional[str] = None,
        layout_type: str = "default",
    ):
        self.run_id = run_id or str(uuid.uuid4())
        self.layout_type = layout_type
        self.run_start_time: Optional[float] = None
        self.run_end_time: Optional[float] = None
        self._run_start_perf: Optional[float] = None  # monotonic, for duration only

        # Consumer-boundary fetch latency: one sample per poll (t2 - t1 in ms)
        self._fetch_latencies_ms: List[float] = []
        # Optional: bytes in each fetched batch (for ground truth)
        self._fetch_batch_bytes: List[int] = []

        # Ground truth bytes (messages * size)
        self.total_bytes_produced: int = 0
        self.total_bytes_consumed: int = 0

        # Produce latencies (for compatibility / optional percentiles)
        self._produce_latencies_ms: List[float] = []

    def start_run(self) -> None:
        """Record run start: wall-clock for DB, monotonic for duration calculations."""
        self.run_start_time = time.time()
        self._run_start_perf = time.perf_counter()

    def end_run(self) -> None:
        """Record run end (wall-clock for DB)."""
        self.run_end_time = time.time()

    def record_fetch_boundary(self, t1: float, t2: float, batch_bytes: int = 0) -> None:
        """
        Record one fetch at the consumer boundary: latency = t2 - t1.
        Call with t1 immediately before poll(), t2 immediately after records are returned.
        """
        latency_ms = (t2 - t1) * 1000.0
        self._fetch_latencies_ms.append(latency_ms)
        self._fetch_batch_bytes.append(batch_bytes)

    def record_produce_latency(self, latency_ms: float, size_bytes: int = 0) -> None:
        """Record one produce latency (for optional produce percentiles)."""
        self._produce_latencies_ms.append(latency_ms)
        # total_bytes_produced is updated separately via add_bytes_produced

    def add_bytes_produced(self, n: int) -> None:
        self.total_bytes_produced += n

    def add_bytes_consumed(self, n: int) -> None:
        self.total_bytes_consumed += n

    def get_fetch_latencies_ms(self) -> List[float]:
        return list(self._fetch_latencies_ms)

    def get_fetch_batch_bytes(self) -> List[int]:
        return list(self._fetch_batch_bytes)

    def get_produce_latencies_ms(self) -> List[float]:
        return list(self._produce_latencies_ms)

    def compute_fetch_latency_summary(
        self, percentiles: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """Compute p50, p95, p99 (and count, mean, min, max) for fetch latency."""
        return compute_latency_summary(
            self._fetch_latencies_ms,
            percentiles=percentiles or DEFAULT_PERCENTILES,
        )

    def compute_produce_latency_summary(
        self, percentiles: Optional[List[int]] = None
    ) -> Dict[str, Any]:
        """Compute latency summary for produce (optional)."""
        return compute_latency_summary(
            self._produce_latencies_ms,
            percentiles=percentiles or DEFAULT_PERCENTILES,
        )

    def to_run_metrics_dict(
        self,
        recovery_latency_ms: Optional[float] = None,
        producer_throughput_mb_s: Optional[float] = None,
        consumer_throughput_mb_s: Optional[float] = None,
        fetch_percentiles: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        Build the canonical metrics dict for this run: fetch percentiles, bytes,
        run metadata, recovery, and JMX throughput. Used for RunRecord and DB insert.
        """
        fetch_summary = self.compute_fetch_latency_summary(
            percentiles=fetch_percentiles or DEFAULT_PERCENTILES
        )
        produce_summary = self.compute_produce_latency_summary(
            percentiles=fetch_percentiles or DEFAULT_PERCENTILES
        )
        return {
            "run_id": self.run_id,
            "layout_type": self.layout_type,
            "run_start_time": self.run_start_time,
            "run_end_time": self.run_end_time,
            "total_bytes_produced": self.total_bytes_produced,
            "total_bytes_consumed": self.total_bytes_consumed,
            "fetch_latency": fetch_summary,
            "fetch_latency_p50_ms": fetch_summary.get("p50"),
            "fetch_latency_p95_ms": fetch_summary.get("p95"),
            "fetch_latency_p99_ms": fetch_summary.get("p99"),
            "produce_latency": produce_summary,
            "recovery_latency_ms": recovery_latency_ms,
            "producer_throughput_mb_s": producer_throughput_mb_s,
            "consumer_throughput_mb_s": consumer_throughput_mb_s,
        }
