# ObjectStoreClient Wrapper

This folder provides a standalone object-store client abstraction and instrumentation wrapper whose only job is to measure object-store cost drivers:

- request counts per operation
- bytes uploaded
- bytes downloaded

It is intentionally independent from Kafka, plugins, and benchmarking harness code.

## What this component does

- Defines a transport-agnostic `ObjectStoreClient` interface
- Wraps any concrete implementation with `InstrumentedObjectStoreClient`
- Counts:
  - `bytes_downloaded` (bytes actually read from response body)
  - `bytes_uploaded` (bytes actually sent on successful upload)
  - `get_count`, `put_count`, `head_count`, `list_count`, `delete_count`
- Measures retries in a measurable way when caller/harness retries:
  - every call attempt increments request count
  - external retries are counted as extra requests
  - upload/download bytes are not double-counted across failed attempts
- Preserves upload/download call shape:
  - upload streams/iterables are passed through (not fully buffered in wrapper)
- Supports:
  - thread-safe counters
  - optional per-request log entries
  - request-log sampling
  - reset between runs
  - per-run JSON summary output

## Exact metrics tracked

Authoritative counters exposed by `get_counters()` and included in run summary JSON:

- `bytes_downloaded`
  - Incremented by bytes actually read from the `get(...)` response body stream
  - If caller reads partial data, only that partial amount is counted
  - Range GETs naturally count only bytes returned for that range
- `bytes_uploaded`
  - Incremented by request payload size for successful `put(...)`
  - Failed upload attempts do not add to this counter
- `get_count`
  - Incremented once per GET attempt
  - External retries count as additional attempts
- `put_count`
  - Incremented once per PUT attempt
  - External retries count as additional attempts
- `head_count`
  - Incremented once per HEAD attempt
  - External retries count as additional attempts
- `list_count`
  - Incremented once per LIST attempt
  - External retries count as additional attempts
- `delete_count`
  - Incremented once per DELETE attempt
  - External retries count as additional attempts

Notes on retry semantics:

- Wrapper does not perform retries internally
- Request counters include retries only when caller/harness retries
- Byte counters avoid double-counting failed attempts
- SDK-internal hidden retries depend on adapter visibility/configuration

## What this component does not do

- No Kafka integration logic
- No plugin/harness-specific logic
- No cost calculation
- No percentile calculations
- No external metrics system dependencies

## Folder contents

- `interfaces.py`: shared interface and data types (`ObjectStoreClient`, `ByteRange`, `ObjectMetadata`, exceptions)
- `instrumented_client.py`: wrapper implementation (`InstrumentedObjectStoreClient`)
- `in_memory_backend.py`: fake/local backend for isolated tests (`InMemoryObjectStoreClient`)
- `test_instrumented_object_store_client.py`: unit tests (stdlib `unittest`)
- `example_run_summary.json`: sample per-run summary

## Prerequisites and setup

For this module only (local backend + tests + demo), no external cloud SDKs are required.

- Python 3.8+ (project baseline)
- Run commands from repository root
- Set `PYTHONPATH=src` so `sprint2_product` imports resolve

Recommended first-time bootstrap (macOS/Linux):

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Optional (for broader repo work, not required for this folder alone):

```bash
python3 -m pip install -r requirements.txt
```

## Quick start (standalone, local backend)

Use this when you want to verify behavior quickly without cloud SDKs.

```python
from sprint2_product.ObjectStoreClient import (
    ByteRange,
    InMemoryObjectStoreClient,
    InstrumentedObjectStoreClient,
)

# 1) Create a concrete backend (here: in-memory fake backend)
backend = InMemoryObjectStoreClient()

# 2) Wrap it with instrumentation
client = InstrumentedObjectStoreClient(
    backend,
    enable_request_logging=True,
    log_sample_rate=1.0,
)

# 3) Normal object-store operations
client.put("demo/file.bin", b"0123456789")
body = client.get("demo/file.bin", byte_range=ByteRange(start=2, end=6))
data = body.read()  # b"2345"
meta = client.head("demo/file.bin")
keys = client.list("demo/")
client.delete("demo/file.bin")

print(data)
print(meta.size_bytes)
print(keys)

# 4) Metrics and run summary
print(client.get_counters())
print(client.get_run_summary_json())

# 5) Optional debug logs (sampled)
print(client.request_logs)
```

## How to run from terminal

From repo root (`/Users/eldarzulic/code/KKYBE`):

### Run unit tests for this module

```bash
PYTHONPATH=src python3 -m unittest -v src/sprint2_product/ObjectStoreClient/test_instrumented_object_store_client.py
```

### Run all tests under this folder

```bash
PYTHONPATH=src python3 -m unittest discover -s src/sprint2_product/ObjectStoreClient -p "test_*.py" -v
```

### Run the demo script

```bash
PYTHONPATH=src python3 src/sprint2_product/ObjectStoreClient/demo.py
```

### Run a quick manual demo inline

```bash
PYTHONPATH=src python3 - <<'PY'
from sprint2_product.ObjectStoreClient import InMemoryObjectStoreClient, InstrumentedObjectStoreClient

backend = InMemoryObjectStoreClient()
client = InstrumentedObjectStoreClient(backend, enable_request_logging=True, log_sample_rate=1.0)

client.put("demo/key", b"hello world")
print(client.get("demo/key").read())
print(client.get_counters())
print(client.get_run_summary_json())
print(client.request_logs)
PY
```

## Integration pattern for real SDK backends

When S3/GCS/Azure/local plugin implementations are available, keep this layering:

1. Implement an adapter class that satisfies `ObjectStoreClient`
2. Keep SDK-specific request logic only inside that adapter
3. Wrap the adapter with `InstrumentedObjectStoreClient`
4. Inject wrapped client into harness/plugin/business logic

This keeps instrumentation reusable and transparent to callers.

### Example adapter shape

```python
from sprint2_product.ObjectStoreClient import ObjectStoreClient, ObjectMetadata, ByteRange

class S3ObjectStoreClient(ObjectStoreClient):
    def __init__(self, s3_client, bucket: str):
        self._s3 = s3_client
        self._bucket = bucket

    def get(self, key: str, byte_range: ByteRange | None = None):
        # translate ByteRange to provider request syntax and return readable body
        ...

    def put(self, key: str, data):
        ...

    def head(self, key: str) -> ObjectMetadata:
        ...

    def list(self, prefix: str) -> list[str]:
        ...

    def delete(self, key: str) -> None:
        ...
```

### Wrapping in the harness/plugin flow

```python
# Build provider adapter (S3/GCS/Azure/local)
provider_client = S3ObjectStoreClient(s3_client=..., bucket="my-bucket")

# Wrap with instrumentation
object_store = InstrumentedObjectStoreClient(
    provider_client,
    enable_request_logging=False,  # enable for debugging
    log_sample_rate=0.1,           # if enabled, sample 10%
)

# Pass into producer/consumer/test harness code
run_workload(object_store)

# At end of run
print(object_store.get_run_summary_json())
```

## Retry semantics

- Wrapper itself does not retry
- Every call attempt observed by wrapper is counted
- If caller/harness retries, it increments the same operation count again
- `bytes_uploaded` increments only when `put` succeeds
- `bytes_downloaded` increments only when response bytes are actually read from `get` stream

## Per-request logs

If enabled, each sampled request log entry includes:

- operation type
- object key/prefix (truncated to 128 chars)
- status (`success` or `error`)
- exception text (if any)
- request latency in ms
- timestamp

## Reset between runs

Call `reset_counters()` before each new benchmark/test run:

```python
object_store.reset_counters()
```

This clears counters/logs. Harness/orchestration code should own run identity and run lifecycle metadata.
