"""
JMX Guardrails: scrape Kafka broker BrokerTopicMetrics for BytesInPerSec and BytesOutPerSec.
Converts to MB/s as producer_throughput_mb_s and consumer_throughput_mb_s.
"""

import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

BYTES_IN_MBEAN = "kafka.server:type=BrokerTopicMetrics,name=BytesInPerSec"
BYTES_OUT_MBEAN = "kafka.server:type=BrokerTopicMetrics,name=BytesOutPerSec"
# Prefer OneMinuteRate (bytes/sec); fall back to any rate-like attribute
RATE_ATTRS = ("OneMinuteRate", "FifteenMinuteRate", "FiveMinuteRate", "MeanRate")
BYTES_PER_MB = 1024.0 * 1024.0


def _bytes_per_sec_to_mb_s(value: float) -> float:
    return value / BYTES_PER_MB if value is not None else 0.0


def scrape_broker_throughput(
    jmx_host: str,
    jmx_port: int = 9999,
) -> Dict[str, Optional[float]]:
    """
    Connect to Kafka broker JMX and read BytesInPerSec and BytesOutPerSec.
    Returns dict with producer_throughput_mb_s (BytesInPerSec → MB/s) and
    consumer_throughput_mb_s (BytesOutPerSec → MB/s). Values are None if JMX unavailable.
    Requires: pip install jmxquery and Java on the host.
    """
    result: Dict[str, Optional[float]] = {
        "producer_throughput_mb_s": None,
        "consumer_throughput_mb_s": None,
    }
    try:
        from jmxquery import JMXConnection, JMXQuery
    except ImportError:
        logger.debug("jmxquery not installed; JMX metrics will be omitted")
        return result

    url = f"service:jmx:rmi:///jndi/rmi://{jmx_host}:{jmx_port}/jmxrmi"
    try:
        conn = JMXConnection(url)
    except Exception as e:
        logger.debug("JMX connection failed (is Java running?): %s", e)
        return result

    try:
        queries = [JMXQuery(BYTES_IN_MBEAN), JMXQuery(BYTES_OUT_MBEAN)]
        metrics = conn.query(queries)
        bytes_in_per_sec: Optional[float] = None
        bytes_out_per_sec: Optional[float] = None
        for m in metrics:
            try:
                val = float(m.value) if m.value is not None else None
            except (TypeError, ValueError):
                continue
            if val is None:
                continue
            qs = getattr(m, "to_query_string", lambda: "")() or ""
            name = (getattr(m, "metric_name", None) or qs) or ""
            if "BytesInPerSec" in qs or "BytesInPerSec" in name:
                if bytes_in_per_sec is None:
                    bytes_in_per_sec = val
            elif "BytesOutPerSec" in qs or "BytesOutPerSec" in name:
                if bytes_out_per_sec is None:
                    bytes_out_per_sec = val
        result["producer_throughput_mb_s"] = _bytes_per_sec_to_mb_s(bytes_in_per_sec) if bytes_in_per_sec is not None else None
        result["consumer_throughput_mb_s"] = _bytes_per_sec_to_mb_s(bytes_out_per_sec) if bytes_out_per_sec is not None else None
    except Exception as e:
        logger.warning("JMX scrape failed: %s", e)
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return result
