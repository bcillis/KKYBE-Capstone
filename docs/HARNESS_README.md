# KKYBE Harness — Bench / Experiment Controller

The Harness is the **source of truth** for running repeatable Kafka experiments: it defines experiment parameters, manages cluster lifecycle (Docker), generates workload, runs cold-read and recovery phases, and collects metrics. One structured record (and one Supabase row) is written per run.

---

## What Was Created

### Directory layout

```
src/prototype/harness/
├── __init__.py
├── cli.py                    # CLI: --experiment, --compose, --no-cold-read, --recovery, etc.
├── controller.py             # HarnessController: repetitions, reset policy, aggregation
├── experiment_runner.py      # ExperimentRunner: one run (workload → cold-read → recovery → metrics → DB)
├── lifecycle/
│   ├── base.py              # ClusterLifecycle interface (start, stop, clean_reset, is_healthy, stop/start_broker)
│   └── docker_manager.py    # DockerComposeLifecycle: docker compose up/down, health check
├── models/
│   └── experiment_spec.py   # ExperimentSpec, WorkloadParams (YAML/JSON), layout_type, notes
├── phases/
│   ├── cold_read_manager.py # Cold-read: produce > retention, verify offload, consume from offset 0
│   ├── cold_read.py         # Simple cold-read phase
│   └── recovery.py          # Stop broker → start broker → probe until first successful read (recovery_latency_ms)
├── workload/
│   └── engine.py            # WorkloadEngine: produce_until_count, consume_from_offset, fetch-boundary latency
└── metrics/
    ├── collector.py         # MetricsCollector: fetch_latency (t1/t2 → p50/p95/p99), bytes, run metadata
    ├── guardrails.py       # ThroughputGuardrail: expected MB/s vs actual
    ├── jmx_scraper.py      # JMX: BytesInPerSec / BytesOutPerSec → producer/consumer_throughput_mb_s
    ├── run_record.py       # RunRecord, to_runs_row(), compute_latency_summary, aggregate_runs
    └── database_client.py  # Supabase: insert one row per run into `runs` table

src/prototype/harness/docker/
└── docker-compose.yml      # Single-broker Kafka + Zookeeper (ports 9092, 9999 JMX)

src/prototype/config/
├── harness_experiment.yaml  # Example experiment spec
└── ...                      # Other YAML configs

docs/
├── HARNESS_README.md        # This file
└── supabase_runs_schema.sql # SQL for Supabase `runs` table
```

### Main concepts

- **Experiment spec (YAML/JSON)**: Single source of truth for plugin type, chunk size, workload params (message size/count, partitions, producers/consumers), repetitions, reset policy, bootstrap servers, topic, throughput guardrail, JMX host/port, optional `layout_type` and `notes`.
- **Workload**: Fixed message size and count, fixed partitions and replication; producers and consumers run with a unique **run_id** per run for traceability.
- **Cold-read phase**: Produce beyond local retention, wait for offload (volume/log verification), then consume from an old offset (e.g. 0) so reads are remote/cold.
- **Recovery phase**: Stop a broker, start it again, then **probe** a known remote offset until the first successful read; `recovery_latency_ms = t_first_read - t_start`.
- **Latency**: Measured at the **consumer boundary** (timestamp before `poll()`, timestamp after records returned); p50/p95/p99 computed over the run; no instrumentation inside Kafka or the storage plugin.
- **JMX guardrails**: Broker metrics `BytesInPerSec` / `BytesOutPerSec` scraped and converted to MB/s (`producer_throughput_mb_s`, `consumer_throughput_mb_s`).
- **Run record**: One JSON file per run (config + summary stats + path to raw time-series); optionally one row in Supabase `runs` with all metrics and metadata.

---

## What the Harness Does

### High-level flow

1. **Load experiment spec** (YAML or JSON).
2. **Start cluster** (if lifecycle is used): Docker Compose brings up Zookeeper and Kafka.
3. **For each repetition**:
   - Optionally **clean reset** (e.g. `full_reset` = down -v, then up) between reps.
   - **Produce** a fixed number of messages with fixed size and run_id.
   - **Throughput guardrail**: Compare actual vs expected MB/s; mark run invalid if deviation exceeds threshold.
   - **Cold-read** (optional): Produce beyond retention, wait for offload, consume from offset 0; record fetch latencies at consumer boundary.
   - **Recovery** (optional): Stop broker, start broker, probe until first successful read; record `recovery_latency_ms`.
   - **JMX scrape**: Read broker BytesInPerSec / BytesOutPerSec → MB/s.
   - **Write run record** (JSON) and **insert one row** into Supabase `runs` (if configured).
4. **Aggregate** runs into `aggregate.json` (e.g. mean/std of numeric stats).
5. **Stop cluster** (if lifecycle was used).

### How Docker sets up the cluster

- **Location**: `src/prototype/harness/docker/docker-compose.yml`.
- **Services**:
  - **zookeeper**: Confluent Zookeeper; client port 2181; health check on 2181.
  - **kafka-1**: Single Confluent Kafka broker; depends on Zookeeper.
- **Ports**:
  - **9092**: Kafka bootstrap (advertised as `PLAINTEXT_HOST://127.0.0.1:9092` for host access).
  - **9999**: JMX (for BytesInPerSec / BytesOutPerSec).
- **Volumes**: `zk_data`, `zk_log`, `kafka1_data` for persistence. A **full_reset** runs `docker compose down -v` then `up -d`, wiping these.
- **Health**: Controller waits until Kafka responds to a bootstrap/metadata check (e.g. consumer list topics) before treating the cluster as ready.

### How to connect to the cluster

- **From your machine (host)**:
  - **Kafka**: `bootstrap_servers: ["localhost:9092"]` (or `127.0.0.1:9092`). This is what the experiment spec should use when the harness runs on the same host as Docker.
- **From another container on the same Docker network**:
  - Use service name and internal port, e.g. `kafka-1:29092` (inter-broker listener).
- **JMX** (for the harness scraper running on the host):
  - `jmx_host: 127.0.0.1` (or `localhost`), `jmx_port: 9999`. Set in the spec or leave default.

So for local runs: set in your experiment YAML:

```yaml
bootstrap_servers:
  - localhost:9092
# Optional; used for throughput guardrail metrics
jmx_host: 127.0.0.1
jmx_port: 9999
```

---

## Running Remotely or on Another Device

Yes. The harness can be set up and run on any machine—another person’s laptop, a lab machine, or a remote server—not only on your local device.

### What the other person / remote machine needs

- **Same software**: Python 3.8+, pip. If they use Docker for the cluster: Docker and Docker Compose.
- **The project**: Clone the repo (e.g. `git clone ...`) or copy the project folder so they have `src/prototype/harness/`, `src/prototype/harness/docker/`, `src/prototype/config/`, `requirements.txt`, `setup.py`, and `docs/`.
- **Install once** (from project root):
  ```bash
  pip install -r requirements.txt
  pip install -e .
  ```
- **Optional**: Java (for JMX throughput metrics), Supabase env vars (if you want runs stored in a shared DB).

### Two ways to run “remotely”

**1. Harness and Kafka on the same (remote) machine**

- On that machine: clone/copy the project, install as above, then run exactly as you would locally:
  ```bash
  cd /path/to/KKYBE
  PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --compose src/prototype/harness/docker -o harness_results
  ```
- Docker will start Kafka on that machine; the spec’s `bootstrap_servers: [localhost:9092]` and `jmx_host: 127.0.0.1` work as-is. No change needed for “someone else’s device” as long as they run the harness there too.

**2. Harness on one machine, Kafka on another (e.g. shared cluster)**

- Run the harness on the remote machine (or your laptop) **without** starting Docker for Kafka. Use `--no-lifecycle`.
- Point the experiment spec at the existing Kafka cluster:
  ```yaml
  bootstrap_servers:
    - kafka-server.example.com:9092
  # If JMX is exposed and reachable from where the harness runs:
  jmx_host: kafka-server.example.com
  jmx_port: 9999
  ```
- Run:
  ```bash
  PYTHONPATH=src harness --experiment config/my_remote_spec.yaml --no-lifecycle -o harness_results
  ```
- The harness only needs network access to the bootstrap and (optionally) JMX hosts. No need for Kafka to be on the same device.

### Sharing setup with someone else

- **Repo**: They clone and follow the README; they use the same commands and the same `src/prototype/config/harness_experiment.yaml` (or a copy they edit for their `bootstrap_servers`).
- **No repo**: Zip the project (or send `src/`, `harness/`, `config/`, `requirements.txt`, `setup.py`, `docs/`). They unzip, run `pip install -r requirements.txt` and `pip install -e .`, then run the harness. They may need to edit the experiment YAML to set `bootstrap_servers` (and `jmx_host`/`jmx_port` if using a remote broker).
- **Supabase**: If you want all runs in one place, create the `runs` table once (e.g. in your Supabase project), share the schema from `docs/supabase_runs_schema.sql`, and have everyone set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in their environment. Then every run (from any device) can insert into the same table.

So: **yes, you can use and set up this harness remotely on someone else’s device**; they install the project and either run Kafka locally with `--compose` or point the spec at a remote cluster with `--no-lifecycle`.

---

## Steps to Run the Harness

### Prerequisites

- Python 3.8+
- Install dependencies: `pip install -r requirements.txt` and `pip install -e .` (from project root).
- For **Docker lifecycle**: Docker and Docker Compose installed.
- For **JMX metrics**: Java on the host (for the `jmxquery` library). If JMX is unavailable, throughput fields will be `None`.
- For **Supabase**: Create the `runs` table using `docs/supabase_runs_schema.sql`, then set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` in the environment.

### 1. Run with Docker (harness starts and stops the cluster)

```bash
# From project root
cd /path/to/KKYBE

# Optional: set Supabase env vars for persisting runs
# export SUPABASE_URL=https://your-project.supabase.co
# export SUPABASE_SERVICE_ROLE_KEY=your-key

# Run experiment: lifecycle from compose, cold-read enabled, output to harness_results
PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --compose src/prototype/harness/docker --output-dir harness_results
```

- The harness will run `docker compose up -d` in `src/prototype/harness/docker`, wait until the cluster is healthy, run the experiment (repetitions from the spec), then run `docker compose down`.
- Results: `harness_results/run_<uuid>.json`, `harness_results/raw/latency_<id>.json`, `harness_results/aggregate.json`. If Supabase is configured, one row per run is inserted into `runs`.

### 2. Run without lifecycle (Kafka already running)

If Kafka is already running (e.g. you started it yourself or use a remote cluster):

```bash
PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --no-lifecycle --output-dir harness_results
```

- Set `bootstrap_servers` (and optionally `jmx_host`/`jmx_port`) in the spec to match your cluster.
- The harness will not start or stop any containers.

### 3. Skip cold-read (produce only)

```bash
PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --compose src/prototype/harness/docker --no-cold-read -o harness_results
```

### 4. Enable recovery phase (stop/start broker, measure recovery_latency_ms)

Requires lifecycle (so the harness can stop/start the broker):

```bash
PYTHONPATH=src harness --experiment src/prototype/config/harness_experiment.yaml --compose src/prototype/harness/docker --recovery -o harness_results
```

### 5. Verbose logging

```bash
PYTHONPATH=src harness -e src/prototype/config/harness_experiment.yaml -c src/prototype/harness/docker -v -o harness_results
```

### 6. Manually start/stop the cluster (same as the harness uses)

```bash
# Start
cd src/prototype/harness/docker && docker compose up -d

# Wait until healthy (or run the harness with --compose src/prototype/harness/docker)
# Then run harness with --no-lifecycle if you prefer not to let the harness manage lifecycle

# Stop
cd src/prototype/harness/docker && docker compose down

# Clean reset (wipe volumes)
cd src/prototype/harness/docker && docker compose down -v && docker compose up -d
```

---

## Experiment Spec (YAML) Reference

Example with all commonly used fields:

```yaml
experiment:
  name: cold-read-test
  plugin_type: mock
  chunk_size_mb: 128
  repetitions: 1
  reset_policy: full_reset   # none | topic_recreate | full_reset
  layout_type: baseline      # optional; e.g. baseline, manifest_chunked, range_fetch
  notes: "Optional run notes"

  bootstrap_servers:
    - localhost:9092
  topic: harness-experiment-topic

  expected_throughput_mb_s: 0.1
  throughput_deviation_threshold: 0.2

  jmx_host: 127.0.0.1       # optional; default 127.0.0.1
  jmx_port: 9999

workload_params:
  message_size: 1024
  message_count: 150000
  partition_count: 6
  replication_factor: 1
  producer_count: 4
  consumer_count: 2
  messages_per_second: 2000
  log_retention_bytes: 52428800
```

- **reset_policy**: `none` (no reset between reps), `topic_recreate`, or `full_reset` (compose down -v, then up).
- **bootstrap_servers**: Where producers/consumers connect (use `localhost:9092` for the provided Docker setup when running on the host).

---

## Output and Supabase

- **Per run**: `harness_results/run_<run_id>.json` (config snapshot, summary stats, paths to raw files), and `harness_results/raw/latency_<id>.json` (per-poll latency and batch bytes).
- **Aggregate**: `harness_results/aggregate.json` (e.g. mean/std across repetitions).
- **Supabase**: If `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` are set, each run inserts one row into the `runs` table. Schema and indexes are in `docs/supabase_runs_schema.sql` (run_id, experiment_name, repetition, layout_type, run_start_time, run_end_time, total_bytes_produced/consumed, message_size_bytes, messages_sent/consumed, producer_count, consumer_count, fetch_latency_p50/p95/p99_ms, recovery_latency_ms, producer/consumer_throughput_mb_s, valid, invalid_reason, notes).

---

## Summary

| Goal | How |
|------|-----|
| Define experiments | YAML/JSON spec (plugin, workload, repetitions, reset, bootstrap, topic, guardrails, JMX). |
| Run cluster locally | Use `--compose src/prototype/harness/docker`; harness runs `docker compose up -d` and `down`. |
| Connect to cluster | Set `bootstrap_servers: [localhost:9092]` for Docker Kafka on the host; JMX at `127.0.0.1:9999`. |
| Produce/consume | WorkloadEngine with fixed message size/count and run_id. |
| Cold-read | Produce > retention, wait for offload, consume from offset 0; latency at consumer boundary. |
| Recovery metric | Stop broker, start broker, probe until first successful read; record recovery_latency_ms. |
| Latency (p50/p95/p99) | Timestamp before poll(), timestamp after records returned; computed outside Kafka. |
| Throughput guardrails | JMX BytesInPerSec / BytesOutPerSec → producer/consumer_throughput_mb_s (MB/s). |
| One record per run | RunRecord JSON + optional one row in Supabase `runs` with all metrics and metadata. |

---

## Testing Plugins with the Harness

To use the harness to **test and compare remote storage plugins** (local, Azure, S3):

1. Set **`plugin_type`** (and optional **`layout_type`**) in the experiment spec so each run is labeled.
2. Run the harness once per plugin (or use the script below); results are stored per run and in Supabase with that `plugin_type`.
3. Compare metrics (fetch_latency_p50/p95/p99_ms, recovery_latency_ms, throughput) across plugin types.

**Details and options:** See **[docs/HARNESS_PLUGIN_TESTING.md](HARNESS_PLUGIN_TESTING.md)** for:
- How the harness relates to plugins (workload driver vs Kafka using the plugin).
- Configuring Kafka to use your plugin so cold-read and recovery exercise it.
- Running the harness per plugin and comparing results.

**Quick start – run harness once per plugin:**

```bash
PYTHONPATH=src python src/prototype/examples/run_harness_by_plugin.py --spec src/prototype/config/harness_experiment.yaml --plugins mock local azure s3 --compose src/prototype/harness/docker -o harness_results
```

This runs the harness for each of `mock`, `local`, `azure`, `s3` (with the same base spec), writes output under `harness_results/<plugin_type>/`, and prints a short summary. Omit `--compose` and add `--no-lifecycle` if Kafka is already running.
