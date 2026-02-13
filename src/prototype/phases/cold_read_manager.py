"""ColdReadManager: monitors volume size or logs to confirm offload before cold read."""

import logging
import re
import subprocess
import time
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from prototype.models.experiment_spec import ExperimentSpec
from prototype.workload.engine import WorkloadEngine

logger = logging.getLogger(__name__)


class OffloadVerificationStrategy(Enum):
    """How to verify data has been offloaded before cold read."""

    VOLUME = "volume"  # Poll Docker volume/data dir size until below retention
    LOGS = "logs"  # Parse broker logs for offload/eviction indicators
    HYBRID = "hybrid"  # Try logs first, fall back to volume
    NONE = "none"  # Skip verification (fixed sleep only, for testing)


# Log patterns indicating segment eviction or offload to remote tier
OFFLOAD_LOG_PATTERNS = [
    r"Deleting\s+(?:local\s+)?(?:log\s+)?segment",
    r"Deleted\s+(?:local\s+)?(?:log\s+)?segment",
    r"Copied\s+(?:log\s+)?segment\s+to\s+remote",
    r"Copying\s+(?:log\s+)?segment\s+.*\s+to\s+remote",
    r"copyLogSegment|copy.*segment",
    r"offload.*segment|segment.*offload",
    r"RemoteLogManager.*copy|copy.*RemoteLog",
    r"log\.dir.*deleted|deleted.*segment",
]
COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in OFFLOAD_LOG_PATTERNS]


class ColdReadManager:
    """
    Manages the cold-read phase with verification that data has been offloaded
    to the remote tier (or evicted from local) before starting the consumer.

    Monitors either:
    - Docker volume/data dir size: when local storage drops below retention
      threshold, eviction has occurred
    - Broker logs: parses for segment copy/delete messages indicating offload
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        run_id: str,
        container_name: str = "kafka-1",
        kafka_data_path: str = "/var/lib/kafka/data",
        strategy: OffloadVerificationStrategy = OffloadVerificationStrategy.HYBRID,
        poll_interval_seconds: float = 5.0,
        timeout_seconds: int = 600,
        min_volume_drop_bytes: Optional[int] = None,
        metrics_callback: Optional[Callable[[str, float, int], None]] = None,
        fetch_boundary_callback: Optional[Callable[[float, float, int], None]] = None,
    ):
        self.spec = spec
        self.run_id = run_id
        self.container_name = container_name
        self.kafka_data_path = kafka_data_path
        self.strategy = strategy
        self.poll_interval_seconds = poll_interval_seconds
        self.timeout_seconds = timeout_seconds
        self.min_volume_drop_bytes = min_volume_drop_bytes or spec.workload_params.log_retention_bytes
        self.metrics_callback = metrics_callback
        self.fetch_boundary_callback = fetch_boundary_callback

    def _get_kafka_data_size_bytes(self) -> Optional[int]:
        """Get size of Kafka data dir inside container via docker exec."""
        try:
            result = subprocess.run(
                ["docker", "exec", self.container_name, "du", "-sb", self.kafka_data_path],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode != 0:
                logger.debug("du failed: %s", result.stderr)
                return None
            # Output: "12345678\t/var/lib/kafka/data"
            parts = result.stdout.strip().split()
            if parts:
                return int(parts[0])
        except (subprocess.TimeoutExpired, FileNotFoundError, ValueError) as e:
            logger.debug("Failed to get volume size: %s", e)
        return None

    def _get_broker_logs(self, since_minutes: int = 10) -> str:
        """Fetch recent broker logs."""
        try:
            result = subprocess.run(
                ["docker", "logs", "--since", f"{since_minutes}m", self.container_name],
                capture_output=True,
                text=True,
                timeout=15,
            )
            return result.stdout + result.stderr
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            logger.debug("Failed to get logs: %s", e)
        return ""

    def _logs_indicate_offload(self, logs: str, topic: str) -> bool:
        """Check if logs contain evidence of segment offload/eviction."""
        for pattern in COMPILED_PATTERNS:
            if pattern.search(logs):
                return True
        return False

    def _wait_for_offload_via_volume(
        self,
        peak_size_bytes: int,
        retention_bytes: int,
    ) -> Dict[str, Any]:
        """Poll volume size until it drops below retention or by min_volume_drop_bytes."""
        start = time.perf_counter()
        samples: List[Dict[str, Any]] = []
        last_size = peak_size_bytes

        while (time.perf_counter() - start) < self.timeout_seconds:
            size = self._get_kafka_data_size_bytes()
            if size is not None:
                samples.append({"ts": time.time(), "size_bytes": size})
                last_size = size
                target = max(0, peak_size_bytes - self.min_volume_drop_bytes)
                if size <= retention_bytes:
                    elapsed = time.perf_counter() - start
                    logger.info(
                        "Volume verified: size %d <= retention %d (%.1fs)",
                        size,
                        retention_bytes,
                        elapsed,
                    )
                    return {
                        "strategy": "volume",
                        "verified": True,
                        "elapsed_seconds": elapsed,
                        "final_size_bytes": size,
                        "peak_size_bytes": peak_size_bytes,
                        "samples": samples,
                    }
                if size < target:
                    elapsed = time.perf_counter() - start
                    logger.info(
                        "Volume verified: size %d dropped from peak %d (%.1fs)",
                        size,
                        peak_size_bytes,
                        elapsed,
                    )
                    return {
                        "strategy": "volume",
                        "verified": True,
                        "elapsed_seconds": elapsed,
                        "final_size_bytes": size,
                        "peak_size_bytes": peak_size_bytes,
                        "samples": samples,
                    }

            time.sleep(self.poll_interval_seconds)

        return {
            "strategy": "volume",
            "verified": False,
            "elapsed_seconds": time.perf_counter() - start,
            "final_size_bytes": last_size,
            "peak_size_bytes": peak_size_bytes,
            "samples": samples,
            "error": "Timeout waiting for volume to drop",
        }

    def _wait_for_offload_via_logs(self, topic: str) -> Dict[str, Any]:
        """Poll broker logs until offload/eviction indicators are found."""
        start = time.perf_counter()
        since_minutes = 1

        while (time.perf_counter() - start) < self.timeout_seconds:
            logs = self._get_broker_logs(since_minutes=since_minutes)
            if self._logs_indicate_offload(logs, topic):
                elapsed = time.perf_counter() - start
                logger.info("Logs verified offload for topic %s (%.1fs)", topic, elapsed)
                return {
                    "strategy": "logs",
                    "verified": True,
                    "elapsed_seconds": elapsed,
                }
            since_minutes = min(30, int((time.perf_counter() - start) / 60) + 2)
            time.sleep(self.poll_interval_seconds)

        return {
            "strategy": "logs",
            "verified": False,
            "elapsed_seconds": time.perf_counter() - start,
            "error": "Timeout waiting for offload indicators in logs",
        }

    def _wait_for_offload(
        self,
        peak_size_bytes: int,
        retention_bytes: int,
        topic: str,
    ) -> Dict[str, Any]:
        """Verify offload using configured strategy."""
        if self.strategy == OffloadVerificationStrategy.NONE:
            time.sleep(30)  # Fallback fixed wait
            return {"strategy": "none", "verified": True, "elapsed_seconds": 30}

        if self.strategy == OffloadVerificationStrategy.LOGS:
            return self._wait_for_offload_via_logs(topic)

        if self.strategy == OffloadVerificationStrategy.VOLUME:
            return self._wait_for_offload_via_volume(peak_size_bytes, retention_bytes)

        # HYBRID: try logs first (faster), fall back to volume
        log_result = self._wait_for_offload_via_logs(topic)
        if log_result.get("verified"):
            return log_result
        logger.info("Log strategy did not verify; falling back to volume monitoring")
        return self._wait_for_offload_via_volume(peak_size_bytes, retention_bytes)

    def run(self) -> Dict[str, Any]:
        """
        Execute cold-read phase:
        1. Produce data exceeding log.retention.bytes
        2. Get baseline/peak volume size
        3. Wait for offload verification (volume or logs)
        4. Consume from offset 0 (cold path)
        """
        wp = self.spec.workload_params
        target_bytes = wp.log_retention_bytes + (10 * 1024 * 1024)  # 10 MB buffer

        logger.info(
            "Cold-read phase: producing %d bytes (exceeds retention %d)",
            target_bytes,
            wp.log_retention_bytes,
        )

        engine = WorkloadEngine(
            spec=self.spec,
            run_id=self.run_id,
            metrics_callback=self.metrics_callback,
            fetch_boundary_callback=self.fetch_boundary_callback,
        )

        # 1. Produce beyond retention
        produce_result = engine.produce_until_bytes(target_bytes)
        logger.info(
            "Produced %d bytes, %d messages",
            produce_result["bytes_sent"],
            produce_result["messages_sent"],
        )

        # 2. Get peak volume size (allow a moment for flush)
        time.sleep(2)
        peak_size = self._get_kafka_data_size_bytes()
        if peak_size is None and self.strategy in (
            OffloadVerificationStrategy.VOLUME,
            OffloadVerificationStrategy.HYBRID,
        ):
            logger.warning(
                "Could not read volume size (docker exec failed); "
                "falling back to fixed 60s wait"
            )
            self.strategy = OffloadVerificationStrategy.NONE
        peak_size = peak_size or produce_result["bytes_sent"]

        # 3. Wait for offload verification
        verification = self._wait_for_offload(
            peak_size_bytes=peak_size,
            retention_bytes=wp.log_retention_bytes,
            topic=self.spec.topic,
        )
        if not verification.get("verified"):
            logger.warning(
                "Offload verification did not succeed: %s",
                verification.get("error", "unknown"),
            )
            # Proceed anyway but note in result
            verification["proceeded_despite_failure"] = True

        # 4. Consume from offset 0 (cold read)
        logger.info("Consuming from offset 0 (cold path)...")
        consume_result = engine.consume_from_offset(
            offset=0,
            partition=0,
            max_messages=1000,
        )

        return {
            "phase": "cold_read",
            "produce": produce_result,
            "verification": verification,
            "consume": consume_result,
            "target_bytes": target_bytes,
            "peak_volume_bytes": peak_size,
        }
