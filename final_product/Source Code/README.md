# Source code (capstone bundle)

This folder is a **self-contained slice** of the KKYBE repository used for the capstone deliverable. It contains the **Kafka experiment harness**, **S3 log metrics pipeline (ObjectStoreClient)**, **remote storage plugin reference code**, **YAML configs**, **examples**, **tests**, and the **Capstone Web App** (backend, Svelte frontend, Supabase migrations).

**Authoritative instructions** for behavior, environment variables, and architecture live under the repository’s [`docs/`](../../docs/) folder. This README summarizes what each part is for and how to run it from **this directory**.

---

## Using `docs/` with this folder

Most guides assume you are at the **repository root** and use paths like `src/prototype/...`. In this capstone layout, code sits **directly under this folder**. When you follow a doc:

| In the documentation | In this capstone bundle (`Source Code/`) |
|----------------------|------------------------------------------|
| `src/prototype/ObjectStoreClient/` | [`ObjectStoreClient/`](./ObjectStoreClient/) |
| `src/prototype/harness/` | [`harness/`](./harness/) |
| `src/prototype/config/` | [`config/`](./config/) |
| `src/prototype/harness/docker/` | [`harness/docker/`](./harness/docker/) |
| `PYTHONPATH=src` | `PYTHONPATH=.` (run commands from this `Source Code` directory) |
| `python3 -m prototype.ObjectStoreClient.main` | `python3 -m ObjectStoreClient.main` (with `PYTHONPATH=.` ) |

Install Python dependencies as described in [`docs/OBJECT_STORE_CLIENT.md`](../../docs/OBJECT_STORE_CLIENT.md) (ObjectStoreClient) and [`docs/HARNESS_README.md`](../../docs/HARNESS_README.md) (harness and Kafka stack). If a component is not present here (for example the full `kafka-remote-test` package layout), clone the full [KKYBE](https://github.com/UWO-ECE-Software-Engineering/KKYBE) repo and use `pip install -r requirements.txt` and `pip install -e .` from the repo root.

---

## [`Web App/`](./Web%20App/) — Capstone web application

**Tiered-storage lab** UI: queue experiments, connect **worker** machines that run the harness, ingest metrics, and view results (Supabase/Postgres-backed).

Do **not** duplicate run instructions here. Follow **[`Web App/README.md`](./Web%20App/README.md)** for backend startup, database variables, worker agent, and deployment notes.

*Note:* [`docs/WEBAPP.md`](../../docs/WEBAPP.md) describes an older **static comparison dashboard** layout under `src/prototype/WebApp` in the full repo. The capstone **Web App** in this folder is the system documented in **`Web App/README.md`**.

---

## [`ObjectStoreClient/`](./ObjectStoreClient/) — S3 access logs → metrics → Supabase

Standalone Python tool: reads **AWS S3 Server Access Logs**, aggregates **object-store cost and operation counts** in a time window, and can insert summaries into **Supabase Postgres**.

**Docs:** [`docs/OBJECT_STORE_CLIENT.md`](../../docs/OBJECT_STORE_CLIENT.md) (prerequisites, `.env`, schema, CLI flags, tests).

**Run (from this directory), after installing `ObjectStoreClient/requirements.txt` and configuring `.env`:**

```bash
export PYTHONPATH=.
python3 -m ObjectStoreClient.main \
  --start-time 2026-02-10T12:00:00+00:00 \
  --end-time 2026-02-10T13:00:00+00:00 \
  --experiment-id exp-001
```

See the doc for S3 bucket/prefix flags and the pytest command for `ObjectStoreClient/tests`.

---

## [`harness/`](./harness/) — Bench / experiment controller

Orchestrates **repeatable Kafka experiments**: Docker (or external) cluster lifecycle, workload, optional **cold-read** and **recovery** phases, **JMX** throughput, consumer-boundary latency, and **run records** (JSON / Supabase `runs`).

**Docs:**

- [`docs/HARNESS_README.md`](../../docs/HARNESS_README.md) — architecture, Docker Compose, CLI flags, outputs.
- [`docs/HARNESS_PLUGIN_TESTING.md`](../../docs/HARNESS_PLUGIN_TESTING.md) — labeling runs by `plugin_type` / `layout_type` and comparing plugins.

**Run (from this directory), with dependencies installed and Docker available if using `--compose`:**

```bash
export PYTHONPATH=.
python3 -m harness.cli \
  --experiment config/harness_experiment.yaml \
  --compose harness/docker \
  --output-dir harness_results
```

Adjust paths to match the table above if you copy commands from `HARNESS_README.md` verbatim (replace `src/prototype/...` with the paths in this folder).

---

## [`kafka_remote_plugin/`](./kafka_remote_plugin/) — Remote storage plugin implementations

Reference **local**, **Azure**, and **S3**-style plugin code used with the broader testing story.

**Docs:** [`kafka_remote_plugin/README.md`](./kafka_remote_plugin/README.md) for API-style usage and env vars; [`docs/PLUGIN_DEVELOPMENT.md`](../../docs/PLUGIN_DEVELOPMENT.md) and [`docs/HARNESS_PLUGIN_TESTING.md`](../../docs/HARNESS_PLUGIN_TESTING.md) for how plugins relate to the harness. The full **`kafka_remote_tester`** / **`kafka-remote-test`** CLI is wired from the **full repository** install—see [`docs/USER_GUIDE.md`](../../docs/USER_GUIDE.md) and [`docs/QUICK_START.md`](../../docs/QUICK_START.md).

---

## [`config/`](./config/)

YAML experiment specs for the harness (for example [`config/harness_experiment.yaml`](./config/harness_experiment.yaml)), plus additional profiles such as stress or Azure-oriented tests. Paths inside these files should match how you run the harness from this tree.

---

## [`examples/`](./examples/)

Sample scripts: harness batching by plugin type, and programmatic tests that import **`kafka_remote_tester`**. The latter require the **full repo** package install; if imports fail, use the complete KKYBE clone and the commands in [`docs/QUICK_START.md`](../../docs/QUICK_START.md).

---

## [`test/`](./test/)

**pytest** suites (unit and integration) for harness and related logic. Run from the full repository with `PYTHONPATH` set as in the main project README, or point `pytest` at these paths once dependencies and package layout match the main repo.

---

## More documentation

| Topic | Document |
|--------|----------|
| Overall framework usage | [`docs/USER_GUIDE.md`](../../docs/USER_GUIDE.md) |
| Quick install and CLI | [`docs/QUICK_START.md`](../../docs/QUICK_START.md) |
| APIs | [`docs/API_REFERENCE.md`](../../docs/API_REFERENCE.md) |
