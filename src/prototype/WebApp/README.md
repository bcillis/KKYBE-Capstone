# Tiered Storage Benchmark WebApp

This `src/prototype/WebApp` directory contains a **SvelteKit + TypeScript + TailwindCSS** dashboard for comparing tiered storage experiment designs.

## What this dashboard compares

- Baseline (broker-coupled tiered storage)
- Option A: Durable metadata cache
- Broker-independent remote read

Metrics included:

- Cost-oriented object-store metrics:
  - `bytes_downloaded`, `bytes_uploaded`
  - `get_count`, `put_count`, `head_count`, `list_count`, `delete_count`
- Latency metrics:
  - `p50`, `p95`, `p99`
  - recovery latency distribution (`samples`)

Derived client-side metrics:

- `total_object_store_bytes = bytes_uploaded + bytes_downloaded`
- `read_amplification = bytes_downloaded / logical_bytes_read`
- Estimated monthly cost using profile:
  - `$0.023` per GB storage
  - `$0.0004` per 1000 GET-like requests (GET/HEAD/LIST)
  - `$0.005` per 1000 PUT requests

## Project structure

In `src/prototype/WebApp`:

- `src/lib/data/mockExperiments.ts` - experiments and metrics
- `src/lib/utils/derivedMetrics.ts` - derived metric and formatting logic
- `src/lib/components/ExperimentSelector.svelte` - multi-select + visibility toggles
- `src/lib/components/ComparisonTable.svelte` - side-by-side metric table with highlights
- `src/lib/components/charts/*` - cost, latency, histogram, and scatter plots
- `src/routes/+page.svelte` - main comparison dashboard page

## Run locally

From `src/prototype/WebApp`:

```bash
npm install
npm run dev
```

Then open the local URL shown by Vite (usually `http://localhost:5173`).

## Cloudflare Pages

Use these settings:

- Root directory: `src/prototype/WebApp`
- Build command: `npm run build`
- Build output directory: `build`
- Node version env var: `NODE_VERSION=22.12.0`

## Notes

- This is intentionally optimized for demo and iteration speed.
- All chart data is local and deterministic for reproducible discussions.
