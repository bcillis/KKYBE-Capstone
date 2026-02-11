"""Unit tests for the instrumented object-store client wrapper."""

import json
import unittest

from sprint2_product.ObjectStoreClient.in_memory_backend import InMemoryObjectStoreClient
from sprint2_product.ObjectStoreClient.instrumented_client import (
    InstrumentedObjectStoreClient,
)
from sprint2_product.ObjectStoreClient.interfaces import ByteRange


class TestInstrumentedObjectStoreClient(unittest.TestCase):
    def test_byte_counting_for_put_and_get(self) -> None:
        backend = InMemoryObjectStoreClient()
        client = InstrumentedObjectStoreClient(backend)
        payload = b"hello-world-bytes"

        client.put("a/key", payload)
        body = client.get("a/key")
        downloaded = body.read()

        self.assertEqual(downloaded, payload)
        counters = client.get_counters()
        self.assertEqual(counters["put_count"], 1)
        self.assertEqual(counters["get_count"], 1)
        self.assertEqual(counters["bytes_uploaded"], len(payload))
        self.assertEqual(counters["bytes_downloaded"], len(payload))

    def test_range_get_counts_only_bytes_returned(self) -> None:
        backend = InMemoryObjectStoreClient()
        backend.put("range/key", b"0123456789")
        client = InstrumentedObjectStoreClient(backend)

        body = client.get("range/key", byte_range=ByteRange(start=2, end=5))
        chunk = body.read()

        self.assertEqual(chunk, b"234")
        self.assertEqual(client.get_counters()["bytes_downloaded"], 3)
        self.assertEqual(client.get_counters()["get_count"], 1)

    def test_retry_behavior_counts_requests_and_not_bytes_twice(self) -> None:
        backend = InMemoryObjectStoreClient()
        backend.put("retry/key", b"retry-data")
        backend.fail_next("get", times=1, retryable=True, key="retry/key")
        client = InstrumentedObjectStoreClient(backend, max_retries=2)

        body = client.get("retry/key")
        data = body.read()

        self.assertEqual(data, b"retry-data")
        counters = client.get_counters()
        self.assertEqual(counters["get_count"], 2)  # initial request + one retry
        self.assertEqual(counters["bytes_downloaded"], len(data))

    def test_put_retry_behavior_counts_requests_and_upload_once(self) -> None:
        backend = InMemoryObjectStoreClient()
        backend.fail_next("put", times=2, retryable=True, key="put/retry")
        client = InstrumentedObjectStoreClient(backend, max_retries=3)
        payload = b"abcde"

        client.put("put/retry", payload)

        counters = client.get_counters()
        self.assertEqual(counters["put_count"], 3)  # initial + two retries
        self.assertEqual(counters["bytes_uploaded"], len(payload))
        self.assertEqual(backend.get("put/retry").read(), payload)

    def test_logging_toggle_and_sampling(self) -> None:
        backend = InMemoryObjectStoreClient()
        client_no_logs = InstrumentedObjectStoreClient(
            backend,
            enable_request_logging=False,
        )
        client_no_logs.put("log/off", b"x")
        client_no_logs.get("log/off").read()

        self.assertEqual(client_no_logs.request_logs, [])

        client_logs = InstrumentedObjectStoreClient(
            backend,
            enable_request_logging=True,
            log_sample_rate=1.0,
        )
        client_logs.put("log/on", b"xyz")
        client_logs.get("log/on").read()

        logs = client_logs.request_logs
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0]["operation"], "put")
        self.assertEqual(logs[1]["operation"], "get")
        self.assertTrue(all(log["status"] == "success" for log in logs))

    def test_reset_and_json_summary(self) -> None:
        backend = InMemoryObjectStoreClient()
        client = InstrumentedObjectStoreClient(
            backend,
            enable_request_logging=True,
            log_sample_rate=1.0,
        )
        client.put("run/key", b"1234")
        client.get("run/key").read()

        summary_before_reset = json.loads(client.get_run_summary_json())
        self.assertEqual(summary_before_reset["metrics"]["put_count"], 1)
        self.assertEqual(summary_before_reset["metrics"]["get_count"], 1)
        self.assertEqual(summary_before_reset["request_logs_emitted"], 2)

        previous_run = summary_before_reset["run_id"]
        client.reset_counters()
        summary_after_reset = json.loads(client.get_run_summary_json())

        self.assertEqual(summary_after_reset["run_id"], previous_run + 1)
        self.assertEqual(summary_after_reset["metrics"]["put_count"], 0)
        self.assertEqual(summary_after_reset["metrics"]["get_count"], 0)
        self.assertEqual(summary_after_reset["request_logs_emitted"], 0)


if __name__ == "__main__":
    unittest.main()
