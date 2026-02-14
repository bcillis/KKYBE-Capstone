# Integrating the Harness to Test Plugins

This guide explains how to use the harness to test and compare **remote storage plugins** (e.g. local, Azure, S3) by running repeatable experiments and labeling each run with `plugin_type` and `layout_type` so you can compare metrics (fetch latency, recovery, throughput) across plugins.

---

## Two Ways the Harness Relates to Plugins

1. **Harness as the experiment driver**  
   The harness runs a fixed workload (produce → optional cold-read → optional recovery), measures consumer-boundary latency, recovery time, and JMX throughput, and writes one **run record** per repetition. It does **not** instantiate or call your plugin code directly. It only:
   - Connects to Kafka as a producer/consumer.
   - Labels each run in the spec with `plugin_type` and optional `layout_type` so you know which plugin or configuration that run was for.

2. **Kafka uses the plugin**  
   If your Kafka cluster is configured to use a remote storage plugin (e.g. tiered storage that offloads segments to your backend), then the **cold-read** and **recovery** phases of the harness will exercise that plugin: producing beyond retention triggers offload, and consuming from an old offset (and recovery after broker restart) triggers reads from remote storage. So the harness indirectly “tests” the plugin by stressing the path that uses it and recording user-visible latency and recovery time.

To integrate the harness with plugin testing you: (a) label runs by plugin, (b) run the harness for each plugin (or each config), and (c) compare results.

---

## Step 1: Label Runs by Plugin

In your **experiment spec** (YAML or JSON), set:

- **`plugin_type`** – Which plugin or backend this run uses (e.g. `mock`, `local`, `azure`, `s3`). Stored in the run record and in Supabase as metadata; use it to filter and compare.
- **`layout_type`** (optional) – Storage layout or variant (e.g. `baseline`, `manifest_chunked`, `range_fetch`). Also stored per run.

Example for testing the “local” plugin:

```yaml
experiment:
  name: cold-read-local-plugin
  plugin_type: local
  layout_type: baseline
  notes: "Local file plugin test"
  # ... bootstrap_servers, topic, repetitions, reset_policy, etc.

workload_params:
  message_size: 1024
  message_count: 150000
  # ...
```

When you run the harness with this spec, every run record (and Supabase row) will have `plugin_type: local` and `layout_type: baseline`, so you can later filter or group by plugin.

---

## Step 2: Run the Harness Once per Plugin (or Config)

**Option A – Manual: different spec per plugin**

- Copy your base spec (e.g. `src/prototype/config/harness_experiment.yaml`) to `src/prototype/config/harness_local.yaml`, `src/prototype/config/harness_azure.yaml`, etc.
- In each file, set `plugin_type` (and optionally `layout_type`, `notes`) to match that plugin.
- Run the harness once per file:

```bash
# Local plugin run
PYTHONPATH=src harness -e src/prototype/config/harness_local.yaml -c src/prototype/harness/docker -o harness_results/local

# Azure plugin run (use a spec that points to Kafka configured for Azure tiered storage)
PYTHONPATH=src harness -e src/prototype/config/harness_azure.yaml -c src/prototype/harness/docker -o harness_results/azure

# S3 plugin run
PYTHONPATH=src harness -e src/prototype/config/harness_s3.yaml -c src/prototype/harness/docker -o harness_results/s3
```

Then compare `harness_results/<plugin>/aggregate.json` or query Supabase filtered by `plugin_type`.

**Option B – Script: loop over plugin types**

Use the provided script that runs the harness once per plugin type with the same base spec (see [Step 4](#step-4-run-harness-per-plugin-script-optional) below). Each run is labeled with that plugin’s `plugin_type` and written to a separate output dir or to Supabase with the same experiment name and different `plugin_type`.

---

## Step 3: Configure Kafka to Use Your Plugin (When Testing Real Offload)

The harness only drives workload and measures latency; it does not configure Kafka. To actually exercise a remote storage plugin:

1. **Configure the Kafka broker** to use your remote storage implementation (e.g. Kafka’s remote log storage / tiered storage, or a custom implementation your broker supports). That usually means:
   - Broker config (e.g. `remote.log.storage.manager.class.name`, or your JVM plugin).
   - Credentials or endpoints (env vars or config) for Azure, S3, or local path.

2. **Use the same experiment spec** (topic, retention, message count, etc.) across runs so that the only variable is the plugin (or plugin config). Then run the harness with `--compose` (if the harness starts Kafka) or `--no-lifecycle` (if you start Kafka yourself with the desired plugin config).

3. **Cold-read and recovery** will then hit the plugin when:
   - Data is produced beyond local retention (offload to remote).
   - Consumers read from an old offset (cold read from remote).
   - Recovery phase restarts the broker and probes until the first successful read (again from remote).

If Kafka is **not** configured with a remote storage plugin, the harness still runs and records metrics; cold-read/recovery will use only local storage. You can use that as a “baseline” and compare with runs where the plugin is enabled.

---

## Step 4: Run Harness per Plugin Script (Optional)

A small script can run the harness once per plugin type so you don’t maintain multiple YAML files. Example location: `src/prototype/examples/run_harness_by_plugin.py`. It:

1. Loads a base experiment spec (e.g. `src/prototype/config/harness_experiment.yaml`).
2. For each plugin type (`mock`, `local`, `azure`, `s3`), overrides `plugin_type` (and optionally `layout_type`, `notes`).
3. Runs the harness (with or without Docker lifecycle) and writes output to e.g. `harness_results/<plugin_type>/` or relies on Supabase for storage.

You can run it like:

```bash
PYTHONPATH=src python src/prototype/examples/run_harness_by_plugin.py --spec src/prototype/config/harness_experiment.yaml --plugins local azure s3 --compose src/prototype/harness/docker
```

Then compare results in `harness_results/` or in Supabase by `plugin_type`.

---

## Step 5: Compare Results

- **From disk:** Compare `harness_results/<plugin>/aggregate.json` (or individual `run_*.json`) across plugins: e.g. `fetch_latency_p50_ms`, `fetch_latency_p99_ms`, `recovery_latency_ms`, `producer_throughput_mb_s`, `consumer_throughput_mb_s`.
- **From Supabase:** Query the `runs` table filtered by `plugin_type` (and optionally `layout_type`, `experiment_name`) and compare the same columns. You can build dashboards or one-off SQL queries.

That gives you a clear integration path: **label runs by plugin → run the harness for each plugin (and optionally each config) → compare harness metrics**. The harness does not need to call your plugin code directly; it tests the plugin indirectly by driving Kafka workload and measuring user-visible latency and recovery when the broker is configured to use that plugin.
