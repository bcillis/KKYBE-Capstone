"""Live integration tests for real S3/Supabase infrastructure.

These tests are intentionally integration-level, not unit-level. They are skipped
unless explicit environment variables are provided.
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import botocore.exceptions
import pytest

from prototype.ObjectStoreClient.aggregator import aggregate_metrics
from prototype.ObjectStoreClient.models import MetricSummary
from prototype.ObjectStoreClient.parser import parse_log_line
from prototype.ObjectStoreClient.s3_source import build_s3_client, iter_s3_log_lines
from prototype.ObjectStoreClient.storage import insert_metric_summary


def _require_live_s3_env() -> tuple[str, str, str | None, str | None]:
    bucket = os.getenv("S3_LOG_BUCKET")
    prefix = os.getenv("S3_LOG_PREFIX", "")
    region = os.getenv("AWS_REGION")
    profile = os.getenv("AWS_PROFILE")
    if not bucket:
        pytest.skip("Set S3_LOG_BUCKET to run live S3 integration tests.")
    return bucket, prefix, region, profile


def _read_and_parse_live_entries() -> list:
    bucket, prefix, region, profile = _require_live_s3_env()
    client = build_s3_client(region_name=region, profile_name=profile or None)
    parsed_entries = []
    for line in iter_s3_log_lines(client, bucket=bucket, prefix=prefix):
        parsed = parse_log_line(line)
        if parsed is not None:
            parsed_entries.append(parsed)
    return parsed_entries


def _require_live_traffic_env() -> tuple[str, str, str | None, str | None]:
    bucket = os.getenv("S3_TRAFFIC_BUCKET")
    prefix = os.getenv("S3_TRAFFIC_PREFIX", "s3logparser-integration")
    region = os.getenv("AWS_REGION")
    profile = os.getenv("AWS_PROFILE")
    if not bucket:
        pytest.skip("Set S3_TRAFFIC_BUCKET to run live S3 operation tests.")
    return bucket, prefix.strip("/"), region, profile


def test_live_s3_object_operations_smoke() -> None:
    """
    Execute real S3 data-plane operations: put/get/head/list/delete.

    This validates AWS credentials and bucket permissions for the workload side.
    """
    bucket, prefix, region, profile = _require_live_traffic_env()
    s3_client = build_s3_client(region_name=region, profile_name=profile or None)
    key = f"{prefix}/{uuid4().hex}.txt"
    payload = b"s3-log-parser-live-operation-test"

    s3_client.put_object(Bucket=bucket, Key=key, Body=payload)
    get_response = s3_client.get_object(Bucket=bucket, Key=key)
    downloaded = get_response["Body"].read()
    get_response["Body"].close()
    assert downloaded == payload

    metadata = s3_client.head_object(Bucket=bucket, Key=key)
    assert metadata["ContentLength"] == len(payload)

    listing = s3_client.list_objects_v2(Bucket=bucket, Prefix=f"{prefix}/")
    listed_keys = [item["Key"] for item in listing.get("Contents", [])]
    assert key in listed_keys

    s3_client.delete_object(Bucket=bucket, Key=key)
    with pytest.raises(botocore.exceptions.ClientError):
        s3_client.head_object(Bucket=bucket, Key=key)


def test_live_s3_read_parse_and_aggregate_path() -> None:
    """
    Validate the full S3 -> parse -> aggregate path against a real bucket.

    If no log lines are present, this test still verifies that the live read
    path executes without crashing.
    """
    parsed_entries = _read_and_parse_live_entries()

    now = datetime.now(timezone.utc)
    start = now - timedelta(days=30)
    end = now
    summary = aggregate_metrics(parsed_entries, start, end)

    assert isinstance(summary, MetricSummary)
    assert summary.bytes_downloaded >= 0
    assert summary.bytes_uploaded >= 0
    assert summary.get_count >= 0
    assert summary.put_count >= 0
    assert summary.head_count >= 0
    assert summary.list_count >= 0
    assert summary.delete_count >= 0


def test_live_optional_supabase_insert() -> None:
    """
    Optionally verify live Supabase insert using currently configured env vars.

    This is skipped if required Supabase env vars are not present.
    """
    required = (
        "SUPABASE_DB_HOST",
        "SUPABASE_DB_PORT",
        "SUPABASE_DB_NAME",
        "SUPABASE_DB_USER",
        "SUPABASE_DB_PASSWORD",
    )
    if any(not os.getenv(name) for name in required):
        pytest.skip("Set SUPABASE_DB_* env vars to run live Supabase insert test.")

    parsed_entries = _read_and_parse_live_entries()
    now = datetime.now(timezone.utc)
    summary = aggregate_metrics(parsed_entries, now - timedelta(days=30), now)

    # This writes one integration test row that can be filtered in Supabase UI.
    insert_metric_summary(
        summary=summary,
        experiment_id="live-s3-integration-test",
        start_time=now - timedelta(minutes=10),
        end_time=now,
    )

    assert True

