"""ExperimentRunner: executes a single run with workload, phases, Source of Truth metrics, and Supabase."""

import json
import logging
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from prototype.lifecycle.base import ClusterLifecycle
from prototype.metrics.collector import MetricsCollector
from prototype.metrics.database_client import DatabaseClient
from prototype.metrics.guardrails import ThroughputGuardrail
from prototype.metrics.jmx_scraper import scrape_broker_throughput
from prototype.metrics.run_record import RunRecord, compute_latency_summary
from prototype.models.experiment_spec import ExperimentSpec
from prototype.phases.cold_read_manager import ColdReadManager, OffloadVerificationStrategy
from prototype.phases.recovery import RecoveryPhase
from prototype.workload.engine import WorkloadEngine

logger = logging.getLogger(__name__)


class ExperimentRunner:
    """
    Runs one experiment repetition: workload, cold-read, recovery,
    Source of Truth metrics (consumer-boundary fetch latency, recovery_latency_ms,
    JMX throughput, total bytes, run metadata), and inserts one row into Supabase runs.
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        lifecycle: ClusterLifecycle,
        output_dir: str = "harness_results",
        run_cold_read: bool = True,
        run_recovery: bool = False,
        cold_read_container: str = "kafka-1",
        cold_read_strategy: OffloadVerificationStrategy = OffloadVerificationStrategy.HYBRID,
        database_client: Optional[DatabaseClient] = None,
    ):
        self.spec = spec
        self.lifecycle = lifecycle
        self.output_dir = output_dir
        self.run_cold_read = run_cold_read
        self.run_recovery = run_recovery
        self.cold_read_container = cold_read_container
        self.cold_read_strategy = cold_read_strategy
        self.database_client = database_client or DatabaseClient()

    def run_single(self, repetition: int) -> RunRecord:
        """Execute one repetition and return RunRecord. Metrics at consumer boundary (outside Kafka/storage)."""
        run_id = str(uuid.uuid4())
        layout_type = self.spec.layout_type or self.spec.plugin_type or "default"
        collector = MetricsCollector(run_id=run_id, layout_type=layout_type)
        collector.start_run()

        def fetch_boundary_cb(t1: float, t2: float, batch_bytes: int):
            collector.record_fetch_boundary(t1, t2, batch_bytes)

        def legacy_cb(op: str, latency_ms: float, size_bytes: int = 0):
            if op == "produce":
                collector.record_produce_latency(latency_ms, size_bytes)
            # fetch is recorded via fetch_boundary_cb

        config_snapshot = self.spec.to_dict()
        summary_stats: Dict[str, Any] = {}
        recovery_latency_ms: Optional[float] = None
        jmx_throughput: Dict[str, Optional[float]] = {}

        try:
            # 1. Workload: produce fixed count with run_id
            engine = WorkloadEngine(
                spec=self.spec,
                run_id=run_id,
                metrics_callback=legacy_cb,
                fetch_boundary_callback=fetch_boundary_cb,
            )
            produce_result = engine.produce_until_count()
            collector.add_bytes_produced(produce_result["bytes_sent"])
            summary_stats["messages_produced"] = produce_result["messages_sent"]
            summary_stats["messages_sent"] = produce_result["messages_sent"]
            summary_stats["bytes_produced"] = produce_result["bytes_sent"]
            summary_stats["message_size_bytes"] = self.spec.workload_params.message_size
            summary_stats["producer_count"] = self.spec.workload_params.producer_count
            summary_stats["consumer_count"] = self.spec.workload_params.consumer_count
            summary_stats["notes"] = getattr(self.spec, "notes", None)

            duration_s = time.perf_counter() - (collector._run_start_perf or 0)
            actual_mb_s = produce_result["bytes_sent"] / duration_s / 1024 / 1024 if duration_s > 0 else 0

            # 2. Throughput guardrail
            guardrail = ThroughputGuardrail(
                expected_mb_s=self.spec.expected_throughput_mb_s,
                deviation_threshold=self.spec.throughput_deviation_threshold,
            )
            valid, msg = guardrail.check(actual_mb_s, produce_result["bytes_sent"], duration_s)
            if not valid:
                collector.end_run()
                record = self._build_record(
                    run_id=run_id,
                    repetition=repetition,
                    config_snapshot=config_snapshot,
                    summary_stats=summary_stats,
                    collector=collector,
                    recovery_latency_ms=recovery_latency_ms,
                    jmx_throughput=jmx_throughput,
                    valid=False,
                    invalid_reason=msg,
                )
                record.save(self.output_dir)
                self.database_client.insert_run(record)
                return record

            # 3. Cold-read phase (optional) – consumer boundary latency recorded via fetch_boundary_cb
            if self.run_cold_read:
                cold = ColdReadManager(
                    spec=self.spec,
                    run_id=run_id,
                    container_name=self.cold_read_container,
                    strategy=self.cold_read_strategy,
                    metrics_callback=legacy_cb,
                    fetch_boundary_callback=fetch_boundary_cb,
                )
                cold_result = cold.run()
                consume_result = cold_result.get("consume", {})
                collector.add_bytes_consumed(consume_result.get("bytes_consumed", 0))
                summary_stats["messages_consumed"] = consume_result.get("messages_consumed", 0)
                fetch_latencies = consume_result.get("latencies_ms", [])
                summary_stats["cold_read"] = compute_latency_summary(fetch_latencies)
                summary_stats["cold_read_verification"] = cold_result.get("verification", {})

            # 4. Recovery phase (optional) – recovery_latency_ms = t_first_read - t_start
            if self.run_recovery:
                recovery = RecoveryPhase(
                    spec=self.spec,
                    lifecycle=self.lifecycle,
                    target_offset=0,
                    target_partition=0,
                )
                rec_result = recovery.run()
                recovery_latency_ms = rec_result.get("recovery_latency_ms") or rec_result.get("recovery_time_ms")
                summary_stats["recovery_time_ms"] = rec_result["recovery_time_ms"]
                summary_stats["recovery_latency_ms"] = recovery_latency_ms

            # 5. JMX guardrails: BytesInPerSec / BytesOutPerSec → MB/s (during/end of run)
            jmx_host = self.spec.jmx_host or "127.0.0.1"
            jmx_throughput = scrape_broker_throughput(jmx_host=jmx_host, jmx_port=self.spec.jmx_port)
            summary_stats["producer_throughput_mb_s"] = jmx_throughput.get("producer_throughput_mb_s")
            summary_stats["consumer_throughput_mb_s"] = jmx_throughput.get("consumer_throughput_mb_s")

            collector.end_run()

            # 6. Build summary from Source of Truth collector (p50, p95, p99, bytes, metadata)
            metrics_dict = collector.to_run_metrics_dict(
                recovery_latency_ms=recovery_latency_ms,
                producer_throughput_mb_s=jmx_throughput.get("producer_throughput_mb_s"),
                consumer_throughput_mb_s=jmx_throughput.get("consumer_throughput_mb_s"),
            )
            summary_stats["total_bytes_produced"] = collector.total_bytes_produced
            summary_stats["total_bytes_consumed"] = collector.total_bytes_consumed
            summary_stats["run_id"] = collector.run_id
            summary_stats["layout_type"] = collector.layout_type
            summary_stats["run_start_time"] = collector.run_start_time
            summary_stats["run_end_time"] = collector.run_end_time
            summary_stats["fetch_latency"] = metrics_dict.get("fetch_latency", {})
            summary_stats["fetch_latency_p50_ms"] = metrics_dict.get("fetch_latency_p50_ms")
            summary_stats["fetch_latency_p95_ms"] = metrics_dict.get("fetch_latency_p95_ms")
            summary_stats["fetch_latency_p99_ms"] = metrics_dict.get("fetch_latency_p99_ms")
            summary_stats["produce_latency"] = metrics_dict.get("produce_latency", {})
            summary_stats["recovery_latency_ms"] = recovery_latency_ms
            summary_stats["error_rate"] = engine.produce_errors / max(1, engine.messages_sent)

            # 7. Raw time-series export (fetch boundary samples)
            raw_dir = Path(self.output_dir) / "raw"
            os.makedirs(raw_dir, exist_ok=True)
            raw_path = raw_dir / f"latency_{run_id}.json"
            batch_bytes = collector.get_fetch_batch_bytes()
            raw_data = [
                {"latency_ms": lat, "batch_bytes": batch_bytes[i] if i < len(batch_bytes) else 0}
                for i, lat in enumerate(collector.get_fetch_latencies_ms())
            ]
            with open(raw_path, "w") as f:
                json.dump(raw_data, f, indent=0)

            record = self._build_record(
                run_id=run_id,
                repetition=repetition,
                config_snapshot=config_snapshot,
                summary_stats=summary_stats,
                collector=collector,
                recovery_latency_ms=recovery_latency_ms,
                jmx_throughput=jmx_throughput,
                raw_path=str(raw_path),
                valid=True,
            )
            record.save(self.output_dir)
            self.database_client.insert_run(record)
            return record

        except Exception as e:
            logger.exception("Run %s failed: %s", run_id, e)
            collector.end_run()
            record = self._build_record(
                run_id=run_id,
                repetition=repetition,
                config_snapshot=config_snapshot,
                summary_stats=summary_stats,
                collector=collector,
                recovery_latency_ms=recovery_latency_ms,
                jmx_throughput=jmx_throughput,
                valid=False,
                invalid_reason=str(e),
            )
            record.save(self.output_dir)
            self.database_client.insert_run(record)
            return record

    def _build_record(
        self,
        run_id: str,
        repetition: int,
        config_snapshot: Dict[str, Any],
        summary_stats: Dict[str, Any],
        collector: MetricsCollector,
        recovery_latency_ms: Optional[float],
        jmx_throughput: Dict[str, Optional[float]],
        raw_path: Optional[str] = None,
        valid: bool = True,
        invalid_reason: Optional[str] = None,
    ) -> RunRecord:
        """Build RunRecord; ensure summary_stats has all Source of Truth fields for DB."""
        if "run_id" not in summary_stats:
            summary_stats["run_id"] = run_id
        if "layout_type" not in summary_stats:
            summary_stats["layout_type"] = collector.layout_type
        if "run_start_time" not in summary_stats:
            summary_stats["run_start_time"] = collector.run_start_time
        if "run_end_time" not in summary_stats:
            summary_stats["run_end_time"] = collector.run_end_time
        if "total_bytes_produced" not in summary_stats:
            summary_stats["total_bytes_produced"] = collector.total_bytes_produced
        if "total_bytes_consumed" not in summary_stats:
            summary_stats["total_bytes_consumed"] = collector.total_bytes_consumed
        if "recovery_latency_ms" not in summary_stats:
            summary_stats["recovery_latency_ms"] = recovery_latency_ms
        if "producer_throughput_mb_s" not in summary_stats:
            summary_stats["producer_throughput_mb_s"] = jmx_throughput.get("producer_throughput_mb_s")
        if "consumer_throughput_mb_s" not in summary_stats:
            summary_stats["consumer_throughput_mb_s"] = jmx_throughput.get("consumer_throughput_mb_s")
        fd = collector.compute_fetch_latency_summary()
        if "fetch_latency_p50_ms" not in summary_stats:
            summary_stats["fetch_latency_p50_ms"] = fd.get("p50")
        if "fetch_latency_p95_ms" not in summary_stats:
            summary_stats["fetch_latency_p95_ms"] = fd.get("p95")
        if "fetch_latency_p99_ms" not in summary_stats:
            summary_stats["fetch_latency_p99_ms"] = fd.get("p99")
        return RunRecord(
            run_id=run_id,
            experiment_name=self.spec.name,
            repetition=repetition,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            config=config_snapshot,
            summary_stats=summary_stats,
            raw_series_path=raw_path,
            raw_latency_path=raw_path,
            valid=valid,
            invalid_reason=invalid_reason,
        )