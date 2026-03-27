#!/usr/bin/env node
/**
 * KKYBE Worker Agent
 *
 * Run this on the machine (VM, cluster, or laptop) where the Kafka test harness runs.
 * It polls the web app for experiment jobs, runs the harness with the selected plugin,
 * and posts metrics back so the Metrics dashboard updates.
 *
 * Required env:
 *   KKYBE_WORKER_TOKEN  - from Register worker on the Workers page
 *   KKYBE_API_BASE_URL  - e.g. https://your-app.onrender.com (no trailing slash)
 *
 * Optional env:
 *   KKYBE_POLL_INTERVAL_MS - milliseconds between queue polls (default 10000)
 *   KKYBE_HEARTBEAT_INTERVAL_MS - milliseconds between heartbeats (default 30000)
 *   KKYBE_HARNESS_CMD - command to run the harness; receives plugin name as first arg (baseline | durable_metadata).
 *                       If unset, the agent injects mock metrics so you can test the flow without a real harness.
 */

const API_BASE = process.env.KKYBE_API_BASE_URL?.replace(/\/+$/, '') || '';
const TOKEN = process.env.KKYBE_WORKER_TOKEN || '';
const POLL_MS = Math.max(2000, parseInt(process.env.KKYBE_POLL_INTERVAL_MS || '10000', 10));
const HEARTBEAT_MS = Math.max(5000, parseInt(process.env.KKYBE_HEARTBEAT_INTERVAL_MS || '30000', 10));
const HARNESS_CMD = process.env.KKYBE_HARNESS_CMD || '';

function clamp(n, min, max) {
  return Math.min(max, Math.max(min, n));
}

function round(n, digits = 2) {
  const factor = 10 ** digits;
  return Math.round(n * factor) / factor;
}

// Fast deterministic RNG so each experiment produces stable but varied mock metrics.
function createRng(seedText) {
  let h = 2166136261;
  const text = String(seedText);
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h += h << 13;
    h ^= h >>> 7;
    h += h << 3;
    h ^= h >>> 17;
    h += h << 5;
    return ((h >>> 0) % 10000) / 10000;
  };
}

function buildMockRows({ experimentId, plugin, workload, brokerRestarts }) {
  const profiles = {
    super_mini: { req: 2.5, latency: 240, recovery: 700 },
    medium: { req: 3.6, latency: 360, recovery: 1050 },
    high: { req: 5.0, latency: 520, recovery: 1550 },
  };
  const profile = profiles[workload] || profiles.medium;
  const restarts = clamp(parseInt(brokerRestarts, 10) || 0, 0, 20);
  const rng = createRng(`${experimentId}:${plugin}:${workload}:${restarts}`);
  const noise = () => 0.92 + rng() * 0.16; // [0.92, 1.08]

  const restartReqFactor = 1 + restarts * 0.05;
  const restartLatFactor = 1 + restarts * 0.075;
  const restartRecFactor = 1 + restarts * 0.21;

  const baselineRequests = profile.req * restartReqFactor * noise();
  const durableReqRatio = 0.31 + rng() * 0.23; // 31%-54% of baseline requests
  const durableRequests = baselineRequests * durableReqRatio;

  const baselineLatency = profile.latency * restartLatFactor * noise();
  const durableLatencyRatio = 0.2 + rng() * 0.17; // 20%-37% of baseline latency
  const durableLatency = baselineLatency * durableLatencyRatio;

  const baselineRecovery = profile.recovery * restartRecFactor * noise();
  const durableRecoveryRatio = 0.11 + rng() * 0.14; // 11%-25% of baseline recovery
  const durableRecovery = baselineRecovery * durableRecoveryRatio;

  return [
    {
      scenario: 'baseline',
      request_count: round(baselineRequests, 2),
      latency_ms: round(Math.max(120, baselineLatency), 1),
      recovery_time_ms: round(Math.max(250, baselineRecovery), 1),
    },
    {
      scenario: 'durable_metadata',
      request_count: round(Math.max(0.8, Math.min(baselineRequests - 0.25, durableRequests)), 2),
      latency_ms: round(Math.max(24, Math.min(baselineLatency - 10, durableLatency)), 1),
      recovery_time_ms: round(Math.max(40, Math.min(baselineRecovery - 25, durableRecovery)), 1),
    },
  ];
}

function log(msg, meta = {}) {
  const ts = new Date().toISOString();
  console.log(JSON.stringify({ ts, msg, ...meta }));
}

async function emit(level, message, meta = {}) {
  log(message, meta);
  await logToServer(level, message, meta);
}

function formatDuration(ms) {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000));
  const mins = Math.floor(totalSeconds / 60);
  const secs = totalSeconds % 60;
  return `${mins}:${String(secs).padStart(2, '0')}`;
}

function progressBar(pct, width = 20) {
  const clamped = clamp(Math.round(pct), 0, 100);
  const filled = Math.round((clamped / 100) * width);
  return `${'='.repeat(filled)}${'-'.repeat(Math.max(0, width - filled))}`;
}

function startProgressReporter({ id, plugin, workload, estimatedMs }) {
  const startMs = Date.now();
  const safeEstimate = Math.max(1500, parseInt(estimatedMs, 10) || 0);
  const milestones = [10, 20, 30, 40, 50, 60, 70, 80, 90];
  let milestoneIndex = 0;
  let overrunWarned = false;
  let finished = false;

  const maybeEmitProgress = async () => {
    if (finished) return;
    const elapsed = Date.now() - startMs;
    const pct = clamp(Math.floor((elapsed / safeEstimate) * 100), 0, 99);
    while (milestoneIndex < milestones.length && pct >= milestones[milestoneIndex]) {
      const mark = milestones[milestoneIndex];
      milestoneIndex += 1;
      await emit('info', `Job #${id} benchmark progress [${progressBar(mark)}] ${mark}%`, {
        plugin,
        workload,
        elapsed_ms: elapsed,
        estimated_ms: safeEstimate,
        eta: formatDuration(Math.max(0, safeEstimate - elapsed)),
      });
    }
    if (!overrunWarned && elapsed > safeEstimate + 1500) {
      overrunWarned = true;
      await emit('warn', `Job #${id} benchmark running longer than estimate`, {
        plugin,
        workload,
        elapsed_ms: elapsed,
        estimated_ms: safeEstimate,
      });
    }
  };

  const timer = setInterval(() => {
    void maybeEmitProgress();
  }, 1000);

  return async (status) => {
    if (finished) return;
    finished = true;
    clearInterval(timer);
    const elapsed = Date.now() - startMs;
    const pct = status === 'completed' ? 100 : clamp(Math.floor((elapsed / safeEstimate) * 100), 0, 99);
    await emit(status === 'completed' ? 'info' : 'warn', `Job #${id} benchmark progress [${progressBar(pct)}] ${pct}%`, {
      plugin,
      workload,
      elapsed_ms: elapsed,
      estimated_ms: safeEstimate,
      eta: status === 'completed' ? '0:00' : formatDuration(Math.max(0, safeEstimate - elapsed)),
      status,
    });
  };
}

async function logToServer(level, message, meta = {}) {
  if (!API_BASE || !TOKEN) return;
  try {
    await fetch(`${API_BASE}/api/workers/logs`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${TOKEN}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ level, message, meta }),
    });
  } catch (_) {}
}

function authHeaders() {
  return {
    Authorization: `Bearer ${TOKEN}`,
    'Content-Type': 'application/json',
  };
}

async function heartbeat() {
  if (!API_BASE || !TOKEN) return false;
  try {
    const res = await fetch(`${API_BASE}/api/workers/heartbeat`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ token: TOKEN }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      log('heartbeat failed', { status: res.status, error: err });
      return false;
    }
    return true;
  } catch (e) {
    log('heartbeat error', { error: e.message });
    return false;
  }
}

async function claimJob() {
  if (!API_BASE || !TOKEN) return null;
  try {
    const res = await fetch(`${API_BASE}/api/experiments/queue`, {
      headers: { Authorization: `Bearer ${TOKEN}` },
    });
    if (!res.ok) return null;
    const data = await res.json();
    return data.job || null;
  } catch (e) {
    log('claim job error', { error: e.message });
    return null;
  }
}

// Resolve workload duration (ms) and broker_restarts from job config; defaults for backward compatibility
function getWorkloadConfig(config) {
  const workload = (config && config.workload) || 'medium';
  const brokerRestarts = Math.max(0, parseInt(config && config.broker_restarts, 10) || 1);
  const durationMs = {
    super_mini: 60 * 1000,   // ~1 minute
    medium: 1500,
    high: 5000,
  }[workload] || 1500;
  return { workload, brokerRestarts, durationMs };
}

async function runHarness(job) {
  const { id: experimentId, plugin, config = {} } = job;
  const { workload, brokerRestarts, durationMs } = getWorkloadConfig(config);
  if (HARNESS_CMD) {
    const { spawn } = require('node:child_process');
    const [cmd, ...args] = HARNESS_CMD.split(/\s+/).filter(Boolean);
    return new Promise((resolve, reject) => {
      const child = spawn(cmd, [...args, plugin], {
        stdio: 'inherit',
        shell: true,
        env: {
          ...process.env,
          KKYBE_PLUGIN: plugin,
          KKYBE_EXPERIMENT_ID: String(experimentId),
          KKYBE_API_BASE_URL: API_BASE,
          KKYBE_WORKLOAD: workload,
          KKYBE_BROKER_RESTARTS: String(brokerRestarts),
        },
      });
      child.on('close', (code) => (code === 0 ? resolve({}) : reject(new Error(`exit ${code}`))));
      child.on('error', reject);
    });
  }
  // No harness: simulate run for durationMs then return mock metrics (vary by workload + broker_restarts)
  await new Promise((r) => setTimeout(r, durationMs));
  return {
    rows: buildMockRows({ experimentId, plugin, workload, brokerRestarts }),
  };
}

async function postMetrics(experimentId, rows) {
  if (!API_BASE) return false;
  try {
    const res = await fetch(`${API_BASE}/api/metrics/ingest`, {
      method: 'POST',
      headers: authHeaders(),
      body: JSON.stringify({ experiment_id: experimentId, rows }),
    });
    if (!res.ok) {
      log('ingest failed', { status: res.status });
      return false;
    }
    return true;
  } catch (e) {
    log('ingest error', { error: e.message });
    return false;
  }
}

async function completeExperiment(id, result) {
  if (!API_BASE || !TOKEN) return false;
  try {
    const res = await fetch(`${API_BASE}/api/experiments/${id}`, {
      method: 'PATCH',
      headers: authHeaders(),
      body: JSON.stringify({ status: 'completed', result }),
    });
    return res.ok;
  } catch (e) {
    log('complete error', { error: e.message });
    return false;
  }
}

async function failExperiment(id, errorMessage) {
  if (!API_BASE || !TOKEN) return false;
  try {
    const res = await fetch(`${API_BASE}/api/experiments/${id}`, {
      method: 'PATCH',
      headers: authHeaders(),
      body: JSON.stringify({ status: 'failed', error_message: errorMessage }),
    });
    return res.ok;
  } catch (e) {
    log('fail error', { error: e.message });
    return false;
  }
}

async function runJob(job) {
  const { id, plugin, config = {} } = job;
  const { workload, brokerRestarts, durationMs } = getWorkloadConfig(config);
  const stopProgress = startProgressReporter({ id, plugin, workload, estimatedMs: durationMs });
  await emit('info', `>>> PICKED UP JOB #${id}`, { plugin, workload, brokerRestarts, mode: HARNESS_CMD ? 'harness' : 'mock' });
  try {
    await emit('info', `Job #${id} started`, { plugin, workload, brokerRestarts });
    const result = await runHarness(job);
    await stopProgress('completed');
    const rows = result?.rows || (Array.isArray(result) ? result : []);
    await emit('info', `Job #${id} harness finished`, { rows: rows.length });

    let ingestOk = true;
    if (rows.length > 0) {
      await emit('info', `Job #${id} posting metrics`, { rows: rows.length });
      ingestOk = await postMetrics(id, rows);
      await emit(ingestOk ? 'info' : 'warn', ingestOk ? `Job #${id} metrics stored` : `Job #${id} metrics ingest failed`, { rows: rows.length });
    }
    const completeOk = await completeExperiment(id, { rows: rows.length, ingest_ok: ingestOk });
    await emit(completeOk ? 'info' : 'warn', completeOk ? `>>> JOB #${id} COMPLETED` : `Job #${id} completion update failed`, {
      plugin,
      rows: rows.length,
      ingestOk,
    });
  } catch (e) {
    await stopProgress('failed');
    await emit('error', `>>> JOB #${id} FAILED`, { plugin, error: e.message });
    const failedOk = await failExperiment(id, e.message);
    if (!failedOk) {
      await emit('warn', `Job #${id} failed status update did not persist`, { plugin });
    }
  }
}

async function main() {
  if (!API_BASE || !TOKEN) {
    console.error('Set KKYBE_API_BASE_URL and KKYBE_WORKER_TOKEN. Get the token from the Workers page.');
    process.exit(1);
  }
  await emit('info', 'Agent started', { apiBase: API_BASE, pollMs: POLL_MS, heartbeatMs: HEARTBEAT_MS, hasHarness: !!HARNESS_CMD });

  let lastHeartbeat = 0;
  while (true) {
    const now = Date.now();
    if (now - lastHeartbeat >= HEARTBEAT_MS) {
      await heartbeat();
      lastHeartbeat = now;
    }

    const job = await claimJob();
    if (job) {
      await runJob(job);
      lastHeartbeat = 0;
      continue;
    }

    await new Promise((r) => setTimeout(r, POLL_MS));
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
