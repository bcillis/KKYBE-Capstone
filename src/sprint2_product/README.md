# Host URL

Deployment URL: https://2a0e326a.kkybe.pages.dev/

# Download Instructions

From repo root:

```bash
git clone <repo-url>
cd KKYBE
python3 -m pip install -r requirements.txt
python3 -m pip install -e .
```

- ObjectStoreClient (`docs/OBJECT_STORE_CLIENT.md`):  
  `python3 -m pip install -r src/prototype/ObjectStoreClient/requirements.txt` then run  
  `PYTHONPATH=src python3 -m prototype.ObjectStoreClient.main --start-time <ISO> --end-time <ISO> --experiment-id <id>`
- Kafka Remote Plugin (`src/prototype/kafka_remote_plugin/README.md`):  
  Use plugin classes from `src/prototype/kafka_remote_plugin/` and run tests via your harness/plugin workflow.
- Harness (`docs/HARNESS_README.md`, `docs/HARNESS_PLUGIN_TESTING.md`):  
  `PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --compose src/prototype/harness/docker -o harness_results`
- WebApp (`docs/WEBAPP.md`):  
  `cd src/prototype/WebApp && npm install && npm run dev`

# New Added Features

## Increment Name: Sprint 2 Deployment-Ready Increment for End-to-End Tiered Storage Metrics Dashboard

Files located in /src/prototype/WebApp

- Built a benchmark comparison dashboard for three experiment designs: Baseline, Durable Metadata, and Broker-Independent Remote Read.
- Surfaces key object-store cost metrics (`bytes_downloaded`, `bytes_uploaded`, `get/put/head/list/delete` counts) and latency metrics (`p50`, `p95`, `p99`, recovery samples).
- Provides a clear comparison workflow with experiment selection, side-by-side metric tables, cost/latency charts, and tradeoff scatter plots.
- Computes derived insights such as total object-store bytes, read amplification, and estimated monthly cost to make decisions easier.

### Core user journey supported end-to-end flow:

- User starts experiment.
- test harness `harness` runs workloads.
- `ObjectStoreClient` parses S3 access logs and aggregates metrics.
- results are stored in Supabase.
- Web App visualizes findings for quick interpretation.

### Deployment Environment:

- Frontend static files are deployed on Cloudflare Pages. Web app remains on Cloudflare Pages backed by managed API/data services for production-scale experiment dashboards.

## Increment Name: Sprint 2 Deployment-Ready Increment for Harness-Based Experiment Orchestration

- Files located in `src/prototype/harness`.
- Implemented a repeatable experiment harness to run controlled workload, cold-read, and recovery scenarios.
- Manages experiment lifecycle, including optional Docker-based cluster start/stop, reset policies, and repetition control.
- Captures benchmark signals such as fetch latency distributions (`p50`, `p95`, `p99`), recovery latency, and throughput guardrail metrics.
- Writes per-run artifacts and structured outputs that feed the ObjectStoreClient + Supabase metrics pipeline.
- Standardizes experiment configuration and execution so design comparisons are consistent across Baseline, Durable Metadata, and Broker-Independent runs.

### Core user journey supported end-to-end flow:

- User selects an experiment spec and starts the harness run.
- Harness provisions or connects to Kafka, executes workload phases, and collects runtime metrics.
- Run outputs are generated and handed off for ObjectStoreClient log-based metric aggregation.
- Aggregated results are stored in Supabase for persistent experiment tracking.
- Web App consumes stored metrics to present side-by-side performance and cost tradeoff analysis.

### Deployment Environment:

- Deployed as a containerized benchmark runner on Azure Container Apps for scheduled and repeatable remote executions.

## Increment Name: Sprint 2 Deployment-Ready Increment for Object Store Metrics Pipeline

- Files located in `/src/prototype/ObjectStoreClient`.
- Implemented a standalone `ObjectStoreClient` to convert S3 access logs into experiment-ready metrics.
- Parses log entries into structured records and computes authoritative cost-driver metrics.
- Tracks `bytes_downloaded`, `bytes_uploaded`, and request counts for `GET`, `PUT`, `HEAD`, `LIST`, and `DELETE` (including retries).
- Stores aggregated experiment summaries in Supabase Postgres for analysis and dashboard consumption.
- Does not execute workload data-plane object operations; it is focused on log-based measurement and metric reporting.
- Integrates with the harness in `src/prototype/harness` to provide consistent, queryable post-run telemetry.

### Core user journey supported end-to-end flow:

- User runs an experiment through the test harness in `src/prototype/harness`.
- Harness drives workload and produces access activity captured in S3 access logs.
- `ObjectStoreClient` parses those logs and computes aggregate storage usage and request metrics.
- Processed metrics are written to Supabase as structured experiment records.
- Web App reads the stored results and presents clear, comparable findings.

### Deployment Environment:

- Deployed as a scheduled container job to process S3 logs and publish metrics to Supabase automatically.
