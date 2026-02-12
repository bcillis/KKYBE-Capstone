"""CLI entrypoint: parse S3 logs, aggregate metrics, and insert into Supabase."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime

from .aggregator import aggregate_metrics
from .models import LogEntry
from .parser import parse_log_line
from .s3_source import build_s3_client, iter_s3_log_lines
from .storage import insert_metric_summary


def _parse_iso_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid datetime format: {value}. Use ISO format."
        ) from exc


def _load_entries_from_s3(
    *,
    bucket: str,
    prefix: str,
    aws_region: str | None,
    aws_profile: str | None,
) -> list[LogEntry]:
    s3_client = build_s3_client(region_name=aws_region, profile_name=aws_profile)
    entries: list[LogEntry] = []
    for line in iter_s3_log_lines(s3_client, bucket=bucket, prefix=prefix):
        parsed = parse_log_line(line)
        if parsed is not None:
            entries.append(parsed)
    return entries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Extract S3 cost metrics and store aggregates in Supabase Postgres."
    )
    parser.add_argument(
        "--s3-bucket",
        help="S3 bucket that stores access logs (default: env S3_LOG_BUCKET)",
    )
    parser.add_argument(
        "--s3-prefix",
        help="S3 prefix for access log objects (default: env S3_LOG_PREFIX or empty)",
    )
    parser.add_argument(
        "--aws-region",
        help="AWS region for S3 client (default: env AWS_REGION)",
    )
    parser.add_argument(
        "--aws-profile",
        help="AWS profile name (default: env AWS_PROFILE)",
    )
    parser.add_argument(
        "--start-time",
        required=True,
        type=_parse_iso_datetime,
        help="Window start in ISO datetime format",
    )
    parser.add_argument(
        "--end-time",
        required=True,
        type=_parse_iso_datetime,
        help="Window end in ISO datetime format",
    )
    parser.add_argument(
        "--experiment-id",
        required=True,
        help="Experiment identifier for persistence",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    s3_bucket = args.s3_bucket or os.getenv("S3_LOG_BUCKET")
    if not s3_bucket:
        raise ValueError("Set --s3-bucket or env S3_LOG_BUCKET.")
    s3_prefix = args.s3_prefix if args.s3_prefix is not None else os.getenv(
        "S3_LOG_PREFIX", ""
    )
    aws_region = args.aws_region or os.getenv("AWS_REGION")
    aws_profile = args.aws_profile or os.getenv("AWS_PROFILE")
    entries = _load_entries_from_s3(
        bucket=s3_bucket,
        prefix=s3_prefix,
        aws_region=aws_region,
        aws_profile=aws_profile,
    )

    summary = aggregate_metrics(entries, args.start_time, args.end_time)
    insert_metric_summary(summary, args.experiment_id, args.start_time, args.end_time)

    # Emit deterministic JSON for CLI visibility.
    print(json.dumps(summary.to_dict(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

