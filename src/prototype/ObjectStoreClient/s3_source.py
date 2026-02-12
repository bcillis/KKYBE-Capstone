"""S3 log source utilities for reading server access logs directly from S3."""

from __future__ import annotations

from typing import Iterator, Optional

import boto3
import botocore.exceptions
from botocore.client import BaseClient


def build_s3_client(
    *,
    region_name: Optional[str] = None,
    profile_name: Optional[str] = None,
) -> BaseClient:
    """Build an S3 client using default credential chain or named profile."""
    if profile_name:
        session = boto3.Session(profile_name=profile_name)
    else:
        session = boto3.Session()
    return session.client("s3", region_name=region_name)


def iter_s3_log_lines(
    s3_client: BaseClient,
    *,
    bucket: str,
    prefix: str = "",
) -> Iterator[str]:
    """
    Iterate raw log lines from all objects under the given S3 prefix.

    Each object is read line-by-line via streaming response body.
    """
    try:
        paginator = s3_client.get_paginator("list_objects_v2")
        pages = paginator.paginate(Bucket=bucket, Prefix=prefix)
        for page in pages:
            for item in page.get("Contents", []):
                key = item["Key"]
                response = s3_client.get_object(Bucket=bucket, Key=key)
                body = response["Body"]
                try:
                    for raw_line in body.iter_lines():
                        yield raw_line.decode("utf-8", errors="replace")
                finally:
                    body.close()
    except botocore.exceptions.BotoCoreError as exc:
        raise RuntimeError(
            f"Failed to read log objects from s3://{bucket}/{prefix}"
        ) from exc

