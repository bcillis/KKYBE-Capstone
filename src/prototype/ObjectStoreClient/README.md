# ObjectStoreClient (Prototype): S3 Logs -> Metrics -> Supabase

This is a standalone Python application that:

1. Reads AWS S3 Server Access Logs directly from S3
2. Parses log lines into structured entries
3. Aggregates authoritative cost-driver metrics within a time window
4. Inserts the aggregated result into Supabase Postgres

It is intentionally independent from Kafka, plugin logic, and test harness logic.

## What it tracks

Authoritative metrics:

- `bytes_downloaded`
  - Sum of `Bytes Sent` for successful `REST.GET.OBJECT`
- `bytes_uploaded`
  - Sum of `Bytes Received` for successful `REST.PUT.OBJECT`
- `get_count`
  - Count of `REST.GET.OBJECT` entries
- `put_count`
  - Count of `REST.PUT.OBJECT` entries
- `head_count`
  - Count of `REST.HEAD.OBJECT` entries
- `list_count`
  - Count of `REST.GET.BUCKET` entries
- `delete_count`
  - Count of `REST.DELETE.OBJECT` entries

Retries are naturally counted because retries appear as separate S3 log entries.

## Project files

- `models.py` - `LogEntry` and `MetricSummary` dataclasses
- `parser.py` - defensive parser for one S3 server access log line
- `aggregator.py` - windowed metric aggregation logic
- `s3_source.py` - list/read log objects directly from S3
- `storage.py` - Supabase Postgres insert using `psycopg2`
- `main.py` - CLI entrypoint
- `schema.sql` - table/index creation SQL
- `tests/` - full pytest test suite

## Prerequisites

- Python 3.8+
- Access to AWS S3 log bucket (if using S3 mode)
- Supabase Postgres credentials (if inserting results)

Install dependencies:

```bash
python3 -m pip install -r src/prototype/ObjectStoreClient/requirements.txt
```

## Environment variables (`.env`)

Create this file:

- `src/prototype/ObjectStoreClient/.env`

Required for Supabase insert:

- `SUPABASE_DB_HOST`
- `SUPABASE_DB_PORT`
- `SUPABASE_DB_NAME`
- `SUPABASE_DB_USER`
- `SUPABASE_DB_PASSWORD`
- `SUPABASE_DB_SSLMODE` (optional, defaults to `require`)

Used for S3 mode (optional if provided via CLI flags):

- `S3_LOG_BUCKET`
- `S3_LOG_PREFIX`
- `AWS_REGION`
- `AWS_PROFILE`
- `S3_TRAFFIC_BUCKET` (optional, for live put/get/head/list/delete integration test)
- `S3_TRAFFIC_PREFIX` (optional, default test prefix)

Load `.env` into your shell:

```bash
set -a
source src/prototype/ObjectStoreClient/.env
set +a
```

## Database setup (Supabase)

Run `schema.sql` in Supabase SQL Editor:

- `src/prototype/ObjectStoreClient/schema.sql`

This creates:

- table: `experiment_metrics`
- indexes on `experiment_id` and `start_time`

## Usage

All commands run from repo root (`/Users/eldarzulic/code/KKYBE`).

### S3 remote mode (directly read S3 logs)

Using CLI flags:

```bash
PYTHONPATH=src python3 -m prototype.ObjectStoreClient.main \
  --s3-bucket my-s3-log-bucket \
  --s3-prefix AWSLogs/123456789012/s3/ \
  --aws-region us-east-1 \
  --start-time 2026-02-10T12:00:00+00:00 \
  --end-time 2026-02-10T13:00:00+00:00 \
  --experiment-id exp-s3-001
```

Using `.env` for S3 values:

```bash
PYTHONPATH=src python3 -m prototype.ObjectStoreClient.main \
  --start-time 2026-02-10T12:00:00+00:00 \
  --end-time 2026-02-10T13:00:00+00:00 \
  --experiment-id exp-s3-002
```

## Important notes

- `s3_source.py` does not create buckets. Bucket must already exist.
- This app does not use AWS SDK for data-plane object operations beyond reading log objects.
- Storage tests mock Postgres; they do not write to real Supabase.
- If Supabase hostname does not resolve, verify exact host/port in Supabase dashboard.

## Run tests

```bash
PYTHONPATH=src python3 -m pytest -q src/prototype/ObjectStoreClient/tests
```

Live integration tests are included in:

- `tests/test_live_s3_integration.py`

They require real env configuration (`S3_LOG_BUCKET` and optionally `SUPABASE_DB_*`) and auto-skip when those values are missing.

Live operation smoke test also supports real S3 data-plane calls (`put/get/head/list/delete`) when `S3_TRAFFIC_BUCKET` is set.

## Example log lines

Sample lines used by tests:

- `src/prototype/ObjectStoreClient/tests/example_log_lines.txt`
