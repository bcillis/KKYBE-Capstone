# Capstone-Web-App

**Kafka Tiered Storage Lab** – Web app to run experiments (baseline vs durable metadata plugin), collect metrics, and connect workers (VM/cluster/laptop) that execute the test harness.

## Quick start

1. **Backend:** Set DB env (Supabase or Postgres, see below). From repo root: `./backend/start.bash` (build frontend first: `cd frontend && npm run build`).
2. **Control panel:** Open `/` – queue experiments, connect workers, view metrics.
3. **Workers:** On the machine where the Kafka harness runs, register a worker at `/workers`, then run the agent with the token (see [Connecting a worker](#connecting-a-worker)).

## Backend DB (Supabase or Postgres)

- **Option A – Supabase:** Set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. For **auto-created tables** (recommended on Render etc.), also set `DATABASE_URL` to your Supabase database URI (Supabase dashboard → Project Settings → Database → Connection string). The server will create `server_logs`, `logs`, `workers`, `experiment_queue`, and `worker_logs` on startup. If you don’t set `DATABASE_URL`, run the SQL migrations once in the Supabase SQL Editor: `20250315010000_workers_experiments_logs.sql` and `20250315020000_worker_logs.sql`.
- **Option B – Postgres only:** Set `DATABASE_URL`; the server runs `ensureSchema` on startup and creates all tables if missing.

## Connecting a worker

Workers are machines (VM, cluster, or laptop) that run the Kafka test harness and poll the app for experiment jobs.

1. In the app, go to **Workers** and click **Register worker**.
2. Copy the **one-liner** shown (it includes the site URL and your token). On the worker machine, paste it in a terminal and run. It downloads the agent from the site and runs it — no manual env vars needed. Or set `KKYBE_API_BASE_URL` and `KKYBE_WORKER_TOKEN` and run `node scripts/run-worker-agent.js` if you have the repo.
3. Optional: point the agent at your real harness with `KKYBE_HARNESS_CMD="./your-harness.sh"`.
4. **Worker logs** appear on the Workers page when the agent is running; you can filter by worker or refresh to see the latest.
5. If you don’t set `KKYBE_HARNESS_CMD`, the agent injects mock metrics so you can test the queue and metrics flow. With a real harness, the script receives the plugin name as an argument and has `KKYBE_EXPERIMENT_ID`, `KKYBE_PLUGIN`, and `KKYBE_API_BASE_URL` in the environment; it should POST metrics to `POST /api/metrics/ingest` or let the agent mark the job completed on exit 0.

## Deploy notes

- **Supabase on Render:** Add **`DATABASE_URL`** in Render’s Environment tab and set it to your Supabase database URI (Project Settings → Database → Connection string, e.g. `postgresql://postgres.[ref]:[password]@...pooler.supabase.com:6543/postgres`). With that set, the app creates all tables on startup and "table workers/experiment_queue not found" goes away. Keep `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` for the app.
- **Seeing an old version after deploy?** The server sends `Cache-Control: no-store` for the app so browsers don’t cache the shell. If you still see old UI, try a hard refresh (Ctrl+Shift+R / Cmd+Shift+R) or an incognito window.

## Experiments and metrics

- **Experiments:** Queue jobs from **Experiments** (plugin: baseline or durable_metadata). Workers claim and run them; results are stored and shown on **Metrics**.
- **Metrics:** Dashboard shows aggregated baseline vs durable_metadata (request reduction, latency, recovery time). Use **Refresh metrics** after runs complete.
