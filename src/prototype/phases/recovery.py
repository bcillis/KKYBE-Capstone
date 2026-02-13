"""Recovery phase: stop broker, probe cold-read from offset 0 until first record, measure recovery_latency_ms."""

import logging
import time
from typing import Any, Dict, Optional, Tuple

from prototype.lifecycle.base import ClusterLifecycle
from prototype.models.experiment_spec import ExperimentSpec

logger = logging.getLogger(__name__)


class RecoveryPhase:
    """
    Measure broker recovery time:
    1. Stop a broker
    2. Record t_start when the Docker container starts (start_broker)
    3. Probe loop: single cold-read from Offset 0 until first successful record
    4. Record t_first_read when first record is returned
    5. recovery_latency_ms = t_first_read - t_start
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        lifecycle: ClusterLifecycle,
        target_offset: int = 0,
        target_partition: int = 0,
        probe_interval_ms: int = 500,
        probe_timeout_s: int = 120,
        broker_id: Optional[int] = None,
    ):
        self.spec = spec
        self.lifecycle = lifecycle
        self.target_offset = target_offset
        self.target_partition = target_partition
        self.probe_interval_ms = probe_interval_ms
        self.probe_timeout_s = probe_timeout_s
        self.broker_id = broker_id

    def run(self) -> Dict[str, Any]:
        logger.info("Recovery phase: stopping broker %s...", self.broker_id)
        self.lifecycle.stop_broker(self.broker_id)
        time.sleep(3)

        logger.info("Recovery phase: starting broker...")
        t_start = time.perf_counter()
        self.lifecycle.start_broker(self.broker_id)

        # Probe: cold-read from Offset 0 until first successful record return
        recovery_latency_ms: Optional[float] = None
        deadline = t_start + self.probe_timeout_s

        while time.perf_counter() < deadline:
            success, t_first_read = self._probe_offset_return_first_read_time(t_start)
            if success and t_first_read is not None:
                recovery_latency_ms = (t_first_read - t_start) * 1000.0
                logger.info("Recovery complete: recovery_latency_ms=%.2f", recovery_latency_ms)
                break
            time.sleep(self.probe_interval_ms / 1000.0)

        if recovery_latency_ms is None:
            raise RuntimeError(
                f"Recovery probe timed out after {self.probe_timeout_s}s; "
                "cluster did not become readable"
            )

        return {
            "phase": "recovery",
            "recovery_time_ms": recovery_latency_ms,
            "recovery_latency_ms": recovery_latency_ms,
            "target_offset": self.target_offset,
            "target_partition": self.target_partition,
        }

    def _probe_offset_return_first_read_time(
        self, t_start: float
    ) -> Tuple[bool, Optional[float]]:
        """
        Try a single cold-read from target offset. Return (True, t_first_read) when
        the first record is returned, (False, None) otherwise.
        t_first_read is the high-resolution time when the first record was received.
        """
        try:
            from kafka import KafkaConsumer
            from kafka.structs import TopicPartition

            consumer = KafkaConsumer(
                self.spec.topic,
                bootstrap_servers=self.spec.bootstrap_servers,
                group_id="harness-recovery-probe",
                auto_offset_reset="none",
                request_timeout_ms=5000,
            )
            tp = TopicPartition(self.spec.topic, self.target_partition)
            consumer.assign([tp])
            consumer.seek(tp, self.target_offset)
            t1 = time.perf_counter()
            records = consumer.poll(timeout_ms=2000)
            t2 = time.perf_counter()
            consumer.close()

            if records and tp in records and len(records[tp]) > 0:
                # First successful record return: use t2 as time when records are available
                return True, t2
            return False, None
        except Exception as e:
            logger.debug("Probe failed: %s", e)
            return False, None
