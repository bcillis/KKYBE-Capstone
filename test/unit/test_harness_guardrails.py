"""Unit tests for harness throughput guardrail and JMX scraper (no broker)."""

import pytest

from prototype.metrics.guardrails import ThroughputGuardrail
from prototype.metrics.jmx_scraper import scrape_broker_throughput, _bytes_per_sec_to_mb_s


class TestThroughputGuardrail:
    """Throughput guardrail: compare actual MB/s to expected; flag if deviation > threshold."""

    def test_no_guardrail_when_expected_none(self):
        g = ThroughputGuardrail(expected_mb_s=None, deviation_threshold=0.2)
        valid, msg = g.check(10.0, 1_000_000, 1.0)
        assert valid is True
        assert "No throughput guardrail" in msg

    def test_valid_when_within_threshold(self):
        g = ThroughputGuardrail(expected_mb_s=10.0, deviation_threshold=0.2)
        valid, msg = g.check(10.0, 10 * 1024 * 1024, 1.0)
        assert valid is True
        valid, _ = g.check(9.0, 9 * 1024 * 1024, 1.0)  # 10% low
        assert valid is True
        valid, _ = g.check(11.0, 11 * 1024 * 1024, 1.0)  # 10% high
        assert valid is True

    def test_invalid_when_above_threshold(self):
        g = ThroughputGuardrail(expected_mb_s=10.0, deviation_threshold=0.2)
        valid, msg = g.check(7.0, 7 * 1024 * 1024, 1.0)  # 30% low
        assert valid is False
        assert "FAILED" in msg
        assert "0.30" in msg or "30" in msg


class TestJmxScraper:
    """JMX scraper: bytes/sec to MB/s; scrape returns dict (no broker = no connection)."""

    def test_bytes_per_sec_to_mb_s(self):
        assert _bytes_per_sec_to_mb_s(1024 * 1024) == pytest.approx(1.0)
        assert _bytes_per_sec_to_mb_s(0) == 0.0

    def test_scrape_without_broker_returns_none_throughput(self):
        # No Kafka/JMX on localhost:19999 → should not raise, return None values
        result = scrape_broker_throughput(jmx_host="127.0.0.1", jmx_port=19999)
        assert "producer_throughput_mb_s" in result
        assert "consumer_throughput_mb_s" in result
        # Either None (connection failed) or float if jmxquery connected to something
        assert result["producer_throughput_mb_s"] is None or isinstance(result["producer_throughput_mb_s"], float)
        assert result["consumer_throughput_mb_s"] is None or isinstance(result["consumer_throughput_mb_s"], float)
