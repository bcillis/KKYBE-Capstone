"""Cold-read phase: produce beyond retention, wait for offload, consume from offset 0."""

import logging
import time
from typing import Any, Callable, Dict, Optional

from prototype.models.experiment_spec import ExperimentSpec
from prototype.workload.engine import WorkloadEngine

logger = logging.getLogger(__name__)


class ColdReadPhase:
    """
    Guarantee remote-only reads by:
    1. Producing data exceeding log.retention.bytes
    2. Waiting for local eviction/offload (segment.ms / retention)
    3. Consumer reads from offset 0 (cold path)
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        run_id: str,
        metrics_callback: Optional[Callable[[str, float, int], None]] = None,
    ):
        self.spec = spec
        self.run_id = run_id
        self.metrics_callback = metrics_callback

    def run(self) -> Dict[str, Any]:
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
        )

        # 1. Produce beyond retention
        produce_result = engine.produce_until_bytes(target_bytes)
        logger.info("Produced %d bytes, %d messages", produce_result["bytes_sent"], produce_result["messages_sent"])

        # 2. Wait for offload (local eviction)
        wait_seconds = 30  # Conservative wait; in production use segment.ms + offload latency
        logger.info("Waiting %ds for local eviction/offload...", wait_seconds)
        time.sleep(wait_seconds)

        # 3. Consume from offset 0 (cold read)
        logger.info("Consuming from offset 0 (cold path)...")
        consume_result = engine.consume_from_offset(offset=0, partition=0, max_messages=1000)

        return {
            "phase": "cold_read",
            "produce": produce_result,
            "consume": consume_result,
            "target_bytes": target_bytes,
            "wait_seconds": wait_seconds,
        }
