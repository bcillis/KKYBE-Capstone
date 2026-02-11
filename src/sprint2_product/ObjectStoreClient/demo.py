"""Standalone demo for the instrumented object-store client wrapper."""

from __future__ import annotations

import json

from sprint2_product.ObjectStoreClient import (
    ByteRange,
    InMemoryObjectStoreClient,
    InstrumentedObjectStoreClient,
    RetryableObjectStoreError,
)


def _print_header(title: str) -> None:
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


def run_basic_demo() -> None:
    _print_header("BASIC DEMO: NORMAL OPERATIONS")

    backend = InMemoryObjectStoreClient()
    client = InstrumentedObjectStoreClient(
        backend,
        enable_request_logging=True,
        log_sample_rate=1.0,
    )

    payload = b"abcdefghijklmnopqrstuvwxyz"
    client.put("demo/file.bin", payload)
    print("put: demo/file.bin")

    body = client.get("demo/file.bin", byte_range=ByteRange(start=2, end=8))
    ranged = body.read()
    print(f"get range [2:8]: {ranged!r}")

    metadata = client.head("demo/file.bin")
    print(f"head size: {metadata.size_bytes} bytes")

    keys = client.list("demo/")
    print(f"list demo/: {keys}")

    client.delete("demo/file.bin")
    print("delete: demo/file.bin")

    print("\nCounters:")
    print(json.dumps(client.get_counters(), indent=2, sort_keys=True))

    print("\nRun summary:")
    print(client.get_run_summary_json())

    print("\nRequest logs:")
    print(json.dumps(client.request_logs, indent=2))


def run_retry_demo() -> None:
    _print_header("RETRY DEMO: TRANSIENT FAILURES")

    backend = InMemoryObjectStoreClient()
    client = InstrumentedObjectStoreClient(
        backend,
        enable_request_logging=True,
        log_sample_rate=1.0,
    )

    # Simulate two transient failures; retries are performed by caller/harness.
    backend.fail_next("put", times=2, retryable=True, key="retry/object")
    for _ in range(3):
        try:
            client.put("retry/object", b"hello-retry")
            break
        except RetryableObjectStoreError:
            continue
    print("put with retries completed: retry/object")

    # Simulate one transient failure; retry is performed by caller/harness.
    backend.fail_next("get", times=1, retryable=True, key="retry/object")
    content = b""
    for _ in range(2):
        try:
            content = client.get("retry/object").read()
            break
        except RetryableObjectStoreError:
            continue
    print(f"get after retry: {content!r}")

    print("\nCounters (notice request counts include retries):")
    print(json.dumps(client.get_counters(), indent=2, sort_keys=True))

    print("\nRun summary:")
    print(client.get_run_summary_json())

    print("\nRequest logs (includes error + success attempts):")
    print(json.dumps(client.request_logs, indent=2))


def main() -> None:
    run_basic_demo()
    run_retry_demo()


if __name__ == "__main__":
    main()
