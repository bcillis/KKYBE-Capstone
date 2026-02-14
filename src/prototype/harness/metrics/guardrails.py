"""Throughput guardrail: flag run if actual deviates from spec."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class ThroughputGuardrail:
    """
    Compare actual throughput (client MB/s or JMX BytesIn/Out) to expected.
    If deviation exceeds threshold, flag run as invalid.
    """

    def __init__(
        self,
        expected_mb_s: Optional[float] = None,
        deviation_threshold: float = 0.2,
    ):
        self.expected_mb_s = expected_mb_s
        self.deviation_threshold = deviation_threshold

    def check(
        self,
        actual_mb_s: float,
        bytes_total: int,
        duration_seconds: float,
    ) -> tuple:
        """
        Returns (valid, message).
        If expected_mb_s is None, always valid (no guardrail).
        """
        if self.expected_mb_s is None:
            return True, "No throughput guardrail configured"

        computed = (bytes_total / duration_seconds / 1024 / 1024) if duration_seconds > 0 else 0
        actual = actual_mb_s if actual_mb_s > 0 else computed

        if self.expected_mb_s == 0:
            return True, "Expected throughput is 0"

        ratio = actual / self.expected_mb_s
        deviation = abs(1.0 - ratio)

        if deviation > self.deviation_threshold:
            msg = (
                f"Throughput guardrail FAILED: actual={actual:.2f} MB/s, "
                f"expected={self.expected_mb_s:.2f} MB/s, "
                f"deviation={deviation:.1%} > {self.deviation_threshold:.1%}"
            )
            logger.warning(msg)
            return False, msg

        return True, f"Throughput OK: {actual:.2f} MB/s (expected {self.expected_mb_s:.2f})"
