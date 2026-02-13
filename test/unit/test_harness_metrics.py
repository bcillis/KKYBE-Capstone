"""Unit tests for harness Source of Truth metrics: MetricsCollector, run_record, guardrails."""

import pytest
import time
from datetime import datetime, timezone

from prototype.metrics.collector import MetricsCollector
from prototype.metrics.run_record import (
    RunRecord,
    compute_latency_summary,
    aggregate_runs,
)


class TestComputeLatencySummary:
    """Test compute_latency_summary (p50, p95, p99)."""

    def test_empty_returns_count_zero(self):
        assert compute_latency_summary([]) == {"count": 0}

    def test_single_value(self):
        r = compute_latency_summary([10.0])
        assert r["count"] == 1
        assert r["mean"] == 10.0
        assert r["min"] == 10.0
        assert r["max"] == 10.0
        assert r["p50"] == 10.0
        assert r["p95"] == 10.0
        assert r["p99"] == 10.0

    def test_percentiles(self):
        # 100 values 1..100; implementation uses idx = int(n*p/100), min(idx, n-1)
        # So p50 → index 50 → value 51, p95 → index 95 → value 96, p99 → index 99 → value 100
        latencies = [float(i) for i in range(1, 101)]
        r = compute_latency_summary(latencies)
        assert r["count"] == 100
        assert r["min"] == 1.0
        assert r["max"] == 100.0
        assert r["p50"] == 51.0
        assert r["p95"] == 96.0
        assert r["p99"] == 100.0


class TestMetricsCollector:
    """Test MetricsCollector: consumer-boundary fetch latency, bytes, run metadata."""

    def test_record_fetch_boundary_and_percentiles(self):
        c = MetricsCollector(run_id="test-uuid", layout_type="baseline")
        c.start_run()
        # Simulate t1/t2 in seconds; latency_ms = (t2-t1)*1000
        c.record_fetch_boundary(0.0, 0.001, 1000)   # 1 ms
        c.record_fetch_boundary(0.0, 0.002, 2000)   # 2 ms
        c.record_fetch_boundary(0.0, 0.003, 3000)   # 3 ms
        c.record_fetch_boundary(0.0, 0.050, 5000)   # 50 ms
        c.record_fetch_boundary(0.0, 0.100, 5000)   # 100 ms
        c.end_run()
        summary = c.compute_fetch_latency_summary()
        assert summary["count"] == 5
        assert summary["p50"] == 3.0
        assert summary["p95"] == 100.0
        assert summary["p99"] == 100.0

    def test_bytes_produced_consumed(self):
        c = MetricsCollector()
        c.add_bytes_produced(1000)
        c.add_bytes_produced(2000)
        c.add_bytes_consumed(500)
        assert c.total_bytes_produced == 3000
        assert c.total_bytes_consumed == 500

    def test_to_run_metrics_dict(self):
        c = MetricsCollector(run_id="run-123", layout_type="manifest_chunked")
        c.start_run()
        c.record_fetch_boundary(0.0, 0.001, 1024)
        c.record_fetch_boundary(0.0, 0.002, 1024)
        c.add_bytes_produced(2048)
        c.add_bytes_consumed(1024)
        c.end_run()
        d = c.to_run_metrics_dict(
            recovery_latency_ms=50.0,
            producer_throughput_mb_s=1.5,
            consumer_throughput_mb_s=1.0,
        )
        assert d["run_id"] == "run-123"
        assert d["layout_type"] == "manifest_chunked"
        assert d["total_bytes_produced"] == 2048
        assert d["total_bytes_consumed"] == 1024
        assert d["recovery_latency_ms"] == 50.0
        assert d["producer_throughput_mb_s"] == 1.5
        assert d["consumer_throughput_mb_s"] == 1.0
        assert "fetch_latency_p50_ms" in d
        assert "fetch_latency_p95_ms" in d
        assert "fetch_latency_p99_ms" in d


class TestRunRecordToRunsRow:
    """Test RunRecord.to_runs_row() for Supabase: all required and optional fields."""

    def test_to_runs_row_has_all_harness_metrics(self):
        summary = {
            "run_id": "550e8400-e29b-41d4-a716-446655440000",
            "layout_type": "baseline",
            "run_start_time": time.time() - 60,
            "run_end_time": time.time(),
            "total_bytes_produced": 1000000,
            "total_bytes_consumed": 500000,
            "message_size_bytes": 1024,
            "messages_sent": 1000,
            "messages_consumed": 500,
            "producer_count": 4,
            "consumer_count": 2,
            "fetch_latency_p50_ms": 2.5,
            "fetch_latency_p95_ms": 10.0,
            "fetch_latency_p99_ms": 25.0,
            "recovery_latency_ms": 1200.0,
            "producer_throughput_mb_s": 1.2,
            "consumer_throughput_mb_s": 0.8,
            "notes": "test run",
        }
        record = RunRecord(
            run_id=summary["run_id"],
            experiment_name="test-exp",
            repetition=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            config={},
            summary_stats=summary,
            valid=True,
        )
        row = record.to_runs_row()
        assert row["run_id"] == summary["run_id"]
        assert row["layout_type"] == "baseline"
        assert row["total_bytes_produced"] == 1000000
        assert row["total_bytes_consumed"] == 500000
        assert row["message_size_bytes"] == 1024
        assert row["messages_sent"] == 1000
        assert row["messages_consumed"] == 500
        assert row["producer_count"] == 4
        assert row["consumer_count"] == 2
        assert row["fetch_latency_p50_ms"] == 2.5
        assert row["fetch_latency_p95_ms"] == 10.0
        assert row["fetch_latency_p99_ms"] == 25.0
        assert row["recovery_latency_ms"] == 1200.0
        assert row["producer_throughput_mb_s"] == 1.2
        assert row["consumer_throughput_mb_s"] == 0.8
        assert row["valid"] is True
        assert row["notes"] == "test run"
        assert "run_start_time" in row
        assert "run_end_time" in row
        assert isinstance(row["run_start_time"], str)
        assert "T" in row["run_start_time"]

    def test_to_runs_row_converts_timestamps_to_iso(self):
        ts = time.time()
        record = RunRecord(
            run_id="id",
            experiment_name="e",
            repetition=0,
            timestamp="",
            config={},
            summary_stats={"run_start_time": ts, "run_end_time": ts + 10},
            valid=True,
        )
        row = record.to_runs_row()
        assert row["run_start_time"].endswith("Z") or "+" in row["run_start_time"]
        assert row["run_end_time"].endswith("Z") or "+" in row["run_end_time"]


class TestAggregateRuns:
    """Test aggregate_runs for multiple RunRecords."""

    def test_aggregate_valid_runs(self):
        records = [
            RunRecord("id1", "exp", 0, "", {}, {"fetch_latency_p50_ms": 1.0, "recovery_latency_ms": 100.0}, valid=True),
            RunRecord("id2", "exp", 1, "", {}, {"fetch_latency_p50_ms": 3.0, "recovery_latency_ms": 200.0}, valid=True),
        ]
        agg = aggregate_runs(records)
        assert agg["valid_count"] == 2
        assert agg["invalid_count"] == 0
        assert agg["fetch_latency_p50_ms_mean"] == 2.0
        assert agg["recovery_latency_ms_mean"] == 150.0
        assert "recovery_latency_ms_std" in agg
        assert "fetch_latency_p50_ms_std" in agg
