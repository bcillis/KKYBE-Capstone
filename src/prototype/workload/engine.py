"""Workload engine: producer/consumer with fixed params and run_id injection."""

import json
import logging
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError
from kafka.structs import TopicPartition

from prototype.models.experiment_spec import ExperimentSpec, WorkloadParams

logger = logging.getLogger(__name__)


def _batch_size_bytes(records: Dict) -> int:
    """Sum of record value lengths for a poll() result."""
    total = 0
    for partition_records in records.values():
        for msg in partition_records:
            total += len(msg.value) if msg.value else 0
    return total


class WorkloadEngine:
    """
    Producer/consumer wrapper with fixed message_size, partition_count,
    replication_factor, and unique run_id in every message metadata.
    Consumer-boundary fetch latency: t1 before poll(), t2 after records returned
    (measurement outside Kafka/storage plugin for user-visible latency).
    """

    def __init__(
        self,
        spec: ExperimentSpec,
        run_id: str,
        metrics_callback: Optional[Callable[[str, float, int], None]] = None,
        fetch_boundary_callback: Optional[Callable[[float, float, int], None]] = None,
    ):
        self.spec = spec
        self.run_id = run_id
        self.wp = spec.workload_params
        self.metrics_callback = metrics_callback
        self.fetch_boundary_callback = fetch_boundary_callback

        self._producer: Optional[KafkaProducer] = None
        self._consumers: List[KafkaConsumer] = []
        self._producer_threads: List[threading.Thread] = []
        self._consumer_threads: List[threading.Thread] = []
        self._running = False

        # Stats
        self.messages_sent = 0
        self.bytes_sent = 0
        self.messages_consumed = 0
        self.bytes_consumed = 0
        self.produce_errors = 0
        self.consume_errors = 0

    def _ensure_topic(self) -> None:
        """Create topic with fixed partitions/replication if not exists."""
        try:
            from kafka.admin import KafkaAdminClient, NewTopic
            admin = KafkaAdminClient(bootstrap_servers=self.spec.bootstrap_servers)
            topics = admin.list_topics()
            if self.spec.topic not in topics:
                admin.create_topics([
                    NewTopic(
                        self.spec.topic,
                        num_partitions=self.wp.partition_count,
                        replication_factor=self.wp.replication_factor,
                    )
                ])
            admin.close()
        except Exception as e:
            logger.warning("Topic creation/check: %s (may already exist)", e)

    def _create_producer(self) -> KafkaProducer:
        return KafkaProducer(
            bootstrap_servers=self.spec.bootstrap_servers,
            acks="all",
            retries=3,
            value_serializer=lambda v: v,
            key_serializer=lambda k: k.encode("utf-8") if k else None,
        )

    def _create_message(self, key: str, seq: int) -> bytes:
        """Generate message with run_id in header/metadata for traceability."""
        payload = {
            "run_id": self.run_id,
            "seq": seq,
            "key": key,
        }
        # Pad to message_size with deterministic content
        body = json.dumps(payload).encode("utf-8")
        pad = max(0, self.wp.message_size - len(body))
        if pad:
            body += b"x" * pad
        return body[: self.wp.message_size]

    def produce_until_count(self) -> Dict[str, int]:
        """Produce exactly message_count messages across producers."""
        self._ensure_topic()
        self._producer = self._create_producer()
        self._running = True

        total = self.wp.message_count
        per_producer = max(1, total // self.wp.producer_count)
        interval = 1.0 / max(1, self.wp.messages_per_second // self.wp.producer_count)

        def produce_worker(producer_id: int, start_seq: int, count: int):
            sent = 0
            seq = start_seq
            while self._running and sent < count:
                try:
                    key = f"run-{self.run_id}-p{producer_id}-{seq}"
                    value = self._create_message(key, seq)
                    t0 = time.perf_counter()
                    future = self._producer.send(
                        self.spec.topic,
                        key=key,
                        value=value,
                    )
                    future.get(timeout=10)
                    latency_ms = (time.perf_counter() - t0) * 1000
                    if self.metrics_callback:
                        self.metrics_callback("produce", latency_ms, len(value))
                    with threading.Lock():
                        self.messages_sent += 1
                        self.bytes_sent += len(value)
                    sent += 1
                    seq += 1
                except KafkaError as e:
                    logger.error("Producer %d error: %s", producer_id, e)
                    self.produce_errors += 1
                time.sleep(interval)

        threads = []
        for i in range(self.wp.producer_count):
            start = i * per_producer
            c = min(per_producer, total - start) if i < self.wp.producer_count - 1 else (total - start)
            t = threading.Thread(target=produce_worker, args=(i, start, c))
            t.start()
            threads.append(t)

        for t in threads:
            t.join()

        if self._producer:
            self._producer.flush()
            self._producer.close()
        self._running = False

        return {"messages_sent": self.messages_sent, "bytes_sent": self.bytes_sent}

    def produce_until_bytes(self, target_bytes: int) -> Dict[str, int]:
        """Produce until total bytes exceeds target (for cold-read: exceed retention)."""
        self._ensure_topic()
        self._producer = self._create_producer()
        self._running = True
        seq = 0
        interval = 1.0 / max(1, self.wp.messages_per_second)

        while self._running and self.bytes_sent < target_bytes:
            try:
                key = f"cold-run-{self.run_id}-{seq}"
                value = self._create_message(key, seq)
                t0 = time.perf_counter()
                future = self._producer.send(self.spec.topic, key=key, value=value)
                future.get(timeout=10)
                latency_ms = (time.perf_counter() - t0) * 1000
                if self.metrics_callback:
                    self.metrics_callback("produce", latency_ms, len(value))
                self.messages_sent += 1
                self.bytes_sent += len(value)
                seq += 1
            except KafkaError as e:
                logger.error("Produce error: %s", e)
                self.produce_errors += 1
            time.sleep(interval)

        if self._producer:
            self._producer.flush()
            self._producer.close()
        self._running = False
        return {"messages_sent": self.messages_sent, "bytes_sent": self.bytes_sent}

    def consume_from_offset(
        self,
        offset: int = 0,
        partition: int = 0,
        max_messages: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Consume from a specific offset (e.g. offset 0 for cold-read).
        Measures fetch latency at consumer boundary: t1 before poll(), t2 after
        records returned (outside Kafka/storage plugin).
        """
        consumer = KafkaConsumer(
            self.spec.topic,
            bootstrap_servers=self.spec.bootstrap_servers,
            group_id=f"harness-{self.run_id}",
            auto_offset_reset="none",
            enable_auto_commit=False,
        )
        tp = TopicPartition(self.spec.topic, partition)
        consumer.assign([tp])
        consumer.seek(tp, offset)

        consumed = 0
        total_bytes = 0
        latencies: List[float] = []

        try:
            while True:
                if max_messages and consumed >= max_messages:
                    break
                t1 = time.perf_counter()
                records = consumer.poll(timeout_ms=5000)
                t2 = time.perf_counter()
                batch_bytes = _batch_size_bytes(records)
                if self.fetch_boundary_callback:
                    self.fetch_boundary_callback(t1, t2, batch_bytes)
                latency_ms = (t2 - t1) * 1000
                latencies.append(latency_ms)
                if self.metrics_callback:
                    self.metrics_callback("fetch", latency_ms, batch_bytes)
                for partition_records in records.values():
                    for msg in partition_records:
                        size = len(msg.value) if msg.value else 0
                        total_bytes += size
                        consumed += 1
                        self.messages_consumed += 1
                        self.bytes_consumed += size
                        if max_messages and consumed >= max_messages:
                            break
                    if max_messages and consumed >= max_messages:
                        break
                if not records:
                    break
        except Exception as e:
            logger.error("Consume error: %s", e)
            self.consume_errors += 1
        finally:
            consumer.close()

        return {
            "messages_consumed": consumed,
            "bytes_consumed": total_bytes,
            "latencies_ms": latencies,
        }
