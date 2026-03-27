const path = require('path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { pathToFileURL } = require('node:url');
const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');

// Load .env from backend directory (start.bash runs from repo root, so cwd .env would be wrong)
// See https://svelte.dev/docs/kit/adapter-node#environment-variables – production doesn't auto-load .env
dotenv.config({ path: process.env.ENV_PATH || path.join(__dirname, '.env') });

// Log crashes so we see why the process might exit after "Server listening"
process.on('uncaughtException', (err) => {
  log.err(err, { event: 'uncaughtException' });
  process.exit(1);
});
process.on('unhandledRejection', (reason, promise) => {
  log.error('unhandledRejection', { reason: String(reason) });
  process.exit(1);
});

const { sql, supabase, hasDbConfigured, initDb, getActive } = require('./db');
const log = require('./log');
const { ensureSchema } = require('./schema');

/** User-facing hint for 503 DB errors; friendly message when tables are missing (e.g. Supabase without DATABASE_URL). */
function dbErrorHint(err) {
  const msg = err && typeof err.message === 'string' ? err.message : String(err);
  if (/relation ".*" does not exist|Could not find the table/.test(msg)) {
    return 'Tables not created yet. On Supabase: set DATABASE_URL to your project URI in Render so tables are created on deploy, or run the migrations in Supabase SQL Editor.';
  }
  return msg;
}

// Startup diagnostics (for Render etc.: confirm env state; active DB resolved later in start())
const envPath = process.env.ENV_PATH || path.join(__dirname, '.env');
const envExists = fs.existsSync(envPath);
log.info('Startup env check', {
  envPath,
  envFileExists: envExists,
  hasDatabaseUrl: Boolean(process.env.DATABASE_URL),
  hasSupabase: Boolean(supabase),
  hasDbConfigured,
});

const app = express();
const PORT = process.env.PORT || 3000;

const allowedOrigins = (process.env.CORS_ORIGIN || '')
  .split(',')
  .map((origin) => origin.trim())
  .filter(Boolean);

app.use(
  cors(
    allowedOrigins.length
      ? {
          origin: (origin, callback) => {
            // Allow non-browser requests (no Origin header) and explicitly allowed frontends
            if (!origin || allowedOrigins.includes(origin)) return callback(null, true);
            return callback(new Error('Not allowed by CORS'));
          },
        }
      : undefined
  )
);
app.use(express.json());

// Health check – "up and running" with a rainbow animation
const HEALTH_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Health</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: system-ui, -apple-system, sans-serif;
      background: linear-gradient(135deg, #1a0a0f 0%, #0d0d1a 50%, #0a0f1a 100%);
      color: #fff;
    }
    .wrap {
      text-align: center;
      padding: 2rem;
    }
    h1 {
      font-size: clamp(1.5rem, 5vw, 2.5rem);
      font-weight: 700;
      margin: 0;
      background: linear-gradient(
        90deg,
        #e40303,
        #ff8c00,
        #ffed00,
        #008026,
        #24408e,
        #732982,
        #e40303
      );
      background-size: 400% 100%;
      -webkit-background-clip: text;
      background-clip: text;
      -webkit-text-fill-color: transparent;
      animation: rainbow 4s linear infinite;
    }
    @keyframes rainbow {
      0% { background-position: 0% 50%; }
      100% { background-position: 400% 50%; }
    }
    .pulse {
      margin-top: 1rem;
      width: 12px;
      height: 12px;
      border-radius: 50%;
      background: linear-gradient(135deg, #e40303, #732982);
      animation: pulse 1.2s ease-in-out infinite;
      margin-left: auto;
      margin-right: auto;
    }
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.6; transform: scale(1.2); }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Up and running</h1>
    <div class="pulse" aria-hidden="true"></div>
  </div>
</body>
</html>`;

app.get('/health', (req, res) => {
  res.type('html').send(HEALTH_HTML);
});

// Avoid 404 in logs when browser requests favicon
app.get('/favicon.ico', (req, res) => res.status(204).end());

function clamp(n, min, max) {
  return Math.min(max, Math.max(min, n));
}

function round(n, digits = 2) {
  const factor = 10 ** digits;
  return Math.round(n * factor) / factor;
}

function randomChoice(values) {
  return values[Math.floor(Math.random() * values.length)];
}

function buildMockRows(workload, brokerRestarts) {
  const profiles = {
    super_mini: { req: 2.5, latency: 240, recovery: 700 },
    medium: { req: 3.6, latency: 360, recovery: 1050 },
    high: { req: 5.0, latency: 520, recovery: 1550 },
  };
  const profile = profiles[workload] || profiles.medium;
  const restarts = clamp(parseInt(brokerRestarts, 10) || 0, 0, 20);
  const noise = () => 0.92 + Math.random() * 0.16; // [0.92, 1.08]

  const restartReqFactor = 1 + restarts * 0.05;
  const restartLatFactor = 1 + restarts * 0.075;
  const restartRecFactor = 1 + restarts * 0.21;

  const baselineRequests = profile.req * restartReqFactor * noise();
  const durableReqRatio = 0.31 + Math.random() * 0.23;
  const durableRequests = baselineRequests * durableReqRatio;

  const baselineLatency = profile.latency * restartLatFactor * noise();
  const durableLatencyRatio = 0.2 + Math.random() * 0.17;
  const durableLatency = baselineLatency * durableLatencyRatio;

  const baselineRecovery = profile.recovery * restartRecFactor * noise();
  const durableRecoveryRatio = 0.11 + Math.random() * 0.14;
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

// GET /api/metrics/demo?runs=N - returns N variable mock experiment rows (no DB required)
app.get('/api/metrics/demo', (req, res) => {
  const runs = Math.min(50, Math.max(1, parseInt(req.query.runs, 10) || 5));
  const rows = [];
  for (let i = 0; i < runs; i++) {
    const workload = randomChoice(['super_mini', 'medium', 'high']);
    const brokerRestarts = Math.floor(Math.random() * 4); // 0..3
    rows.push(...buildMockRows(workload, brokerRestarts));
  }
  res.json(rows);
});

// GET /api/metrics - returns all rows from logs (optional ?experiment_id=N for one experiment)
app.get('/api/metrics', async (req, res) => {
  const active = getActive();
  if (!active) {
    return res.status(503).json({
      error: 'Database not configured',
      hint: 'Set SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY, or DATABASE_URL. One must be reachable at startup.',
    });
  }
  const experimentIdParam = req.query.experiment_id;
  const experimentId = experimentIdParam != null && experimentIdParam !== '' ? parseInt(String(experimentIdParam), 10) : null;
  const filterByExperiment = Number.isFinite(experimentId);
  try {
    let rows;
    if (active.type === 'supabase') {
      let q = active.client.from('logs').select('*');
      if (filterByExperiment) q = q.eq('experiment_id', experimentId);
      const { data, error } = await q;
      if (error) throw error;
      rows = data || [];
    } else {
      rows = filterByExperiment
        ? await active.client`SELECT * FROM logs WHERE experiment_id = ${experimentId}`
        : await active.client`SELECT * FROM logs`;
    }
    log.debug('GET /api/metrics', { rowCount: rows.length, experimentId: filterByExperiment ? experimentId : undefined });
    res.json(rows);
  } catch (err) {
    log.err(err, { route: '/api/metrics' });
    res.status(503).json({
      error: 'Database unavailable',
      hint: dbErrorHint(err),
    });
  }
});

// ---------- Workers (VM/laptop/cluster registration) ----------
function getWorkerToken(req) {
  const auth = req.headers.authorization;
  if (auth && auth.startsWith('Bearer ')) return auth.slice(7).trim();
  return (req.body && req.body.token) || (req.query && req.query.token) || null;
}

async function dbListWorkers(active) {
  if (active.type === 'supabase') {
    const { data, error } = await active.client.from('workers').select('id, token, name, last_heartbeat_at, status, created_at').order('created_at', { ascending: false });
    if (error) throw error;
    return data || [];
  }
  return active.client`
    SELECT id, token, name, last_heartbeat_at, status, created_at
    FROM workers
    ORDER BY created_at DESC
  `;
}

app.post('/api/workers/register', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const name = (req.body && req.body.name) || 'Unnamed worker';
  const token = crypto.randomBytes(24).toString('hex');
  try {
    if (active.type === 'supabase') {
      const { data, error } = await active.client.from('workers').insert({ token, name, status: 'offline' }).select('id, token, name, status, created_at').single();
      if (error) throw error;
      return res.status(201).json(data);
    }
    const [row] = await active.client`
      INSERT INTO workers (token, name, status)
      VALUES (${token}, ${name}, 'offline')
      RETURNING id, token, name, status, created_at
    `;
    return res.status(201).json(row);
  } catch (err) {
    log.err(err, { route: '/api/workers/register' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

app.post('/api/workers/heartbeat', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const token = getWorkerToken(req);
  if (!token) return res.status(401).json({ error: 'Missing worker token (Authorization: Bearer <token> or body.token)' });
  const now = new Date().toISOString();
  try {
    if (active.type === 'supabase') {
      const { data: workers, error: findErr } = await active.client.from('workers').select('id').eq('token', token);
      if (findErr || !workers || workers.length === 0) return res.status(401).json({ error: 'Invalid token' });
      const { error: upErr } = await active.client.from('workers').update({ last_heartbeat_at: now, status: 'online' }).eq('id', workers[0].id);
      if (upErr) throw upErr;
      return res.json({ ok: true, worker_id: workers[0].id });
    }
    const rows = await active.client`SELECT id FROM workers WHERE token = ${token}`;
    if (!rows || rows.length === 0) return res.status(401).json({ error: 'Invalid token' });
    await active.client`UPDATE workers SET last_heartbeat_at = ${now}, status = 'online' WHERE id = ${rows[0].id}`;
    return res.json({ ok: true, worker_id: rows[0].id });
  } catch (err) {
    log.err(err, { route: '/api/workers/heartbeat' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

app.get('/api/workers', async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  try {
    const rows = await dbListWorkers(active);
    return res.json(rows);
  } catch (err) {
    log.err(err, { route: '/api/workers' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// Download the worker agent script (no env needed; run with one-liner from Workers page)
app.get('/api/worker-agent', (req, res) => {
  const scriptPath = path.join(__dirname, '../scripts/run-worker-agent.js');
  if (!fs.existsSync(scriptPath)) {
    return res.status(404).json({ error: 'Agent script not found' });
  }
  res.type('application/javascript').sendFile(scriptPath);
});

// Worker sends logs (Bearer token); stored for display on the website
app.post('/api/workers/logs', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const token = getWorkerToken(req);
  if (!token) return res.status(401).json({ error: 'Missing worker token' });
  const workerId = await getWorkerIdByToken(active, token);
  if (!workerId) return res.status(401).json({ error: 'Invalid token' });
  const message = (req.body && req.body.message) || '';
  const level = (req.body && req.body.level) || 'info';
  const meta = req.body && req.body.meta != null ? req.body.meta : null;
  if (!message) return res.status(400).json({ error: 'Missing message' });
  try {
    if (active.type === 'supabase') {
      const { error } = await active.client.from('worker_logs').insert({ worker_id: workerId, level, message, meta });
      if (error) throw error;
      return res.status(201).json({ ok: true });
    }
    await active.client`INSERT INTO worker_logs (worker_id, level, message, meta) VALUES (${workerId}, ${level}, ${message}, ${meta != null ? JSON.stringify(meta) : null})`;
    return res.status(201).json({ ok: true });
  } catch (err) {
    log.err(err, { route: '/api/workers/logs' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// List worker logs (anyone on the website can view)
app.get('/api/worker-logs', async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const workerId = req.query.worker_id != null ? parseInt(req.query.worker_id, 10) : null;
  const limit = Math.min(500, Math.max(1, parseInt(req.query.limit, 10) || 100));
  try {
    if (active.type === 'supabase') {
      let q = active.client.from('worker_logs').select('id, worker_id, level, message, meta, created_at').order('created_at', { ascending: false }).limit(limit);
      if (Number.isFinite(workerId)) q = q.eq('worker_id', workerId);
      const { data, error } = await q;
      if (error) throw error;
      return res.json(data || []);
    }
    const rows = Number.isFinite(workerId)
      ? await active.client`SELECT id, worker_id, level, message, meta, created_at FROM worker_logs WHERE worker_id = ${workerId} ORDER BY created_at DESC LIMIT ${limit}`
      : await active.client`SELECT id, worker_id, level, message, meta, created_at FROM worker_logs ORDER BY created_at DESC LIMIT ${limit}`;
    return res.json(rows);
  } catch (err) {
    log.err(err, { route: '/api/worker-logs' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// ---------- Experiment queue ----------
async function getWorkerIdByToken(active, token) {
  if (active.type === 'supabase') {
    const { data, error } = await active.client.from('workers').select('id').eq('token', token).limit(1);
    if (error || !data || data.length === 0) return null;
    return data[0].id;
  }
  const rows = await active.client`SELECT id FROM workers WHERE token = ${token} LIMIT 1`;
  return rows && rows[0] ? rows[0].id : null;
}

app.post('/api/experiments', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const plugin = (req.body && req.body.plugin) || 'baseline';
  const config = (req.body && req.body.config) || {};
  if (!['baseline', 'durable_metadata'].includes(plugin)) return res.status(400).json({ error: 'Invalid plugin; use baseline or durable_metadata' });
  try {
    if (active.type === 'supabase') {
      const { data, error } = await active.client.from('experiment_queue').insert({ plugin, config, status: 'pending' }).select('id, plugin, config, status, created_at').single();
      if (error) throw error;
      return res.status(201).json(data);
    }
    const [row] = await active.client`
      INSERT INTO experiment_queue (plugin, config, status)
      VALUES (${plugin}, ${JSON.stringify(config)}, 'pending')
      RETURNING id, plugin, config, status, created_at
    `;
    return res.status(201).json(row);
  } catch (err) {
    log.err(err, { route: '/api/experiments' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

app.get('/api/experiments', async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const statusFilter = (req.query && req.query.status) || null;
  const limit = Math.min(100, Math.max(1, parseInt(req.query.limit, 10) || 50));
  try {
    if (active.type === 'supabase') {
      let q = active.client.from('experiment_queue').select('id, worker_id, plugin, config, status, created_at, started_at, completed_at, result, error_message').order('created_at', { ascending: false }).limit(limit);
      if (statusFilter) q = q.eq('status', statusFilter);
      const { data, error } = await q;
      if (error) throw error;
      return res.json(data || []);
    }
    const rows = statusFilter
      ? await active.client`SELECT id, worker_id, plugin, config, status, created_at, started_at, completed_at, result, error_message FROM experiment_queue WHERE status = ${statusFilter} ORDER BY created_at DESC LIMIT ${limit}`
      : await active.client`SELECT id, worker_id, plugin, config, status, created_at, started_at, completed_at, result, error_message FROM experiment_queue ORDER BY created_at DESC LIMIT ${limit}`;
    return res.json(rows);
  } catch (err) {
    log.err(err, { route: '/api/experiments' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// Worker polls this to claim next pending job (requires Bearer token)
app.get('/api/experiments/queue', async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const token = getWorkerToken(req);
  if (!token) return res.status(401).json({ error: 'Missing worker token' });
  const workerId = await getWorkerIdByToken(active, token);
  if (!workerId) return res.status(401).json({ error: 'Invalid token' });
  const now = new Date().toISOString();
  try {
    if (active.type === 'supabase') {
      const { data: pending, error: findErr } = await active.client.from('experiment_queue').select('id, plugin, config').eq('status', 'pending').order('created_at', { ascending: true }).limit(1);
      if (findErr || !pending || pending.length === 0) return res.json({ job: null });
      const job = pending[0];
      const { error: upErr } = await active.client.from('experiment_queue').update({ status: 'running', worker_id: workerId, started_at: now }).eq('id', job.id).eq('status', 'pending');
      if (upErr) throw upErr;
      const { data: updated } = await active.client.from('experiment_queue').select('id, plugin, config, status, started_at').eq('id', job.id).single();
      return res.json({ job: updated || job });
    }
    const pending = await active.client`SELECT id, plugin, config FROM experiment_queue WHERE status = 'pending' ORDER BY created_at ASC LIMIT 1`;
    if (!pending || pending.length === 0) return res.json({ job: null });
    const job = pending[0];
    const updated = await active.client`
      UPDATE experiment_queue
      SET status = 'running', worker_id = ${workerId}, started_at = ${now}
      WHERE id = ${job.id} AND status = 'pending'
      RETURNING id, plugin, config, status, started_at
    `;
    if (!updated || updated.length === 0) return res.json({ job: null });
    return res.json({ job: updated[0] });
  } catch (err) {
    log.err(err, { route: '/api/experiments/queue' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

app.patch('/api/experiments/:id', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const id = parseInt(req.params.id, 10);
  if (!Number.isFinite(id)) return res.status(400).json({ error: 'Invalid experiment id' });
  const { status, result, error_message } = req.body || {};
  if (!['running', 'completed', 'failed'].includes(status)) return res.status(400).json({ error: 'Invalid status' });
  const now = new Date().toISOString();
  try {
    if (active.type === 'supabase') {
      const updates = { status };
      if (status === 'completed' || status === 'failed') updates.completed_at = now;
      if (result != null) updates.result = result;
      if (error_message != null) updates.error_message = error_message;
      const { data, error } = await active.client.from('experiment_queue').update(updates).eq('id', id).select('id, status, completed_at').single();
      if (error) throw error;
      if (!data) return res.status(404).json({ error: 'Experiment not found' });
      return res.json(data);
    }
    const updates = status === 'completed' || status === 'failed'
      ? active.client`UPDATE experiment_queue SET status = ${status}, completed_at = ${now}, result = ${result != null ? JSON.stringify(result) : null}, error_message = ${error_message ?? null} WHERE id = ${id} RETURNING id, status, completed_at`
      : active.client`UPDATE experiment_queue SET status = ${status}, result = ${result != null ? JSON.stringify(result) : null}, error_message = ${error_message ?? null} WHERE id = ${id} RETURNING id, status`;
    const rows = await updates;
    if (!rows || rows.length === 0) return res.status(404).json({ error: 'Experiment not found' });
    return res.json(rows[0]);
  } catch (err) {
    log.err(err, { route: 'PATCH /api/experiments/:id' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

app.delete('/api/experiments/:id', async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const id = parseInt(req.params.id, 10);
  if (!Number.isFinite(id)) return res.status(400).json({ error: 'Invalid experiment id' });
  try {
    if (active.type === 'supabase') {
      const { data, error } = await active.client.from('experiment_queue').update({ status: 'cancelled' }).eq('id', id).in('status', ['pending']).select('id, status').single();
      if (error) throw error;
      if (!data) return res.status(404).json({ error: 'Experiment not found or not pending' });
      return res.json(data);
    }
    const rows = await active.client`UPDATE experiment_queue SET status = 'cancelled' WHERE id = ${id} AND status = 'pending' RETURNING id, status`;
    if (!rows || rows.length === 0) return res.status(404).json({ error: 'Experiment not found or not pending' });
    return res.json(rows[0]);
  } catch (err) {
    log.err(err, { route: 'DELETE /api/experiments/:id' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// Add 'cancelled' to experiment_queue status if not in schema (Supabase migration already has status; we use cancelled only in DELETE). Schema allows any TEXT; we're good.

// ---------- Metrics ingest (worker posts results after run) ----------
app.post('/api/metrics/ingest', express.json(), async (req, res) => {
  const active = getActive();
  if (!active) return res.status(503).json({ error: 'Database not configured' });
  const experimentId = req.body && req.body.experiment_id != null ? parseInt(req.body.experiment_id, 10) : null;
  const rows = Array.isArray(req.body && req.body.rows) ? req.body.rows : [];
  if (rows.length === 0) return res.status(400).json({ error: 'Missing or empty body.rows' });
  const valid = rows.filter((r) => r && (r.scenario === 'baseline' || r.scenario === 'durable_metadata') && Number.isFinite(Number(r.request_count)) && Number.isFinite(Number(r.latency_ms)) && Number.isFinite(Number(r.recovery_time_ms)));
  if (valid.length === 0) return res.status(400).json({ error: 'No valid rows; need scenario, request_count, latency_ms, recovery_time_ms' });
  try {
    if (active.type === 'supabase') {
      const inserts = valid.map((r) => ({
        experiment_id: Number.isFinite(experimentId) ? experimentId : null,
        scenario: r.scenario,
        request_count: Number(r.request_count),
        latency_ms: Number(r.latency_ms),
        recovery_time_ms: Number(r.recovery_time_ms),
      }));
      const { data, error } = await active.client.from('logs').insert(inserts).select('id');
      if (error) throw error;
      return res.status(201).json({ inserted: data ? data.length : inserts.length });
    }
    for (const r of valid) {
      await active.client`
        INSERT INTO logs (experiment_id, scenario, request_count, latency_ms, recovery_time_ms)
        VALUES (${Number.isFinite(experimentId) ? experimentId : null}, ${r.scenario}, ${Number(r.request_count)}, ${Number(r.latency_ms)}, ${Number(r.recovery_time_ms)})
      `;
    }
    return res.status(201).json({ inserted: valid.length });
  } catch (err) {
    log.err(err, { route: '/api/metrics/ingest' });
    return res.status(503).json({ error: 'Database error', hint: dbErrorHint(err) });
  }
});

// GET /api/logs – server logs from DB (hidden; uses single active DB, no double read)
app.get('/api/logs', async (req, res) => {
  const active = getActive();
  if (!active) {
    return res.status(503).json({
      error: 'Database not configured',
      hint: 'Set SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY, or DATABASE_URL. One must be reachable at startup.',
    });
  }
  const limit = Math.min(500, Math.max(1, parseInt(req.query.limit, 10) || 100));
  async function fetchLogs() {
    if (active.type === 'supabase') {
      const { data, error } = await active.client
        .from('server_logs')
        .select('id, level, message, meta, created_at')
        .order('created_at', { ascending: false })
        .limit(limit);
      if (error) throw error;
      return data || [];
    }
    return active.client`
      SELECT id, level, message, meta, created_at
      FROM server_logs
      ORDER BY created_at DESC
      LIMIT ${limit}
    `;
  }
  try {
    const rows = await fetchLogs();
    return res.json(rows);
  } catch (err) {
    if (active.type === 'postgres' && (err.code === '42P01' || /relation "server_logs" does not exist/i.test(err.message))) {
      try {
        await ensureSchema(active.client);
        log.info('Self-heal: server_logs table created (was missing)', {});
        const retryRows = await fetchLogs();
        return res.json(retryRows);
      } catch (e) {
        log.err(e, { route: '/api/logs', context: 'ensureSchema self-heal' });
        return res.status(503).json({ error: 'Database unavailable', hint: dbErrorHint(e) });
      }
    }
    log.err(err, { route: '/api/logs' });
    res.status(503).json({
      error: 'Database unavailable',
      hint: dbErrorHint(err),
    });
  }
});

// GET /jitter - small random delay + optional light read (for latency/probe checks)
app.get('/jitter', async (req, res) => {
  const jitterMs = 25 + Math.floor(Math.random() * 125);
  const doLightRead = Math.random() < 0.2;

  await new Promise((resolve) => setTimeout(resolve, jitterMs));

  let fileSize = 0;
  if (doLightRead) {
    try {
      const stat = await fs.promises.stat(path.join(__dirname, 'package.json'));
      fileSize = stat.size;
    } catch {
      fileSize = 0;
    }
  }

  res.status(200).json({
    ok: true,
    jitterMs,
    fileSize,
    ts: new Date().toISOString(),
  });
});

// Prevent caching of the app shell so deploys show up immediately (browser/CDN often cache HTML)
app.use((req, res, next) => {
  if (!req.path.startsWith('/api') && req.path !== '/health' && req.path !== '/favicon.ico') {
    res.setHeader('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0');
    res.setHeader('Pragma', 'no-cache');
  }
  next();
});

// SvelteKit handles everything else (/, /dashboard, static assets, etc.)
// Expects frontend built to frontend/build (run from repo root so path resolves)
const handlerPath = path.join(__dirname, '../frontend/build/handler.js');
const handlerUrl = pathToFileURL(handlerPath).href;

async function start() {
  // When DATABASE_URL is set (Render Postgres or Supabase DB URI), ensure all tables exist before resolving active DB.
  // This fixes Supabase deploys: set DATABASE_URL to Supabase project URI so workers/experiment_queue/etc. are created.
  if (sql) {
    try {
      await ensureSchema(sql);
      log.info('Schema ensured (tables created if not existing)', {});
    } catch (err) {
      log.err(err, { context: 'ensureSchema on startup' });
      process.exit(1);
    }
  }

  const active = await initDb();
  if (active) {
    log.info('DB active', { type: active.type });
    if (active.type === 'supabase') {
      log.info('Using Supabase for app queries', {});
    }
  } else if (hasDbConfigured) {
    log.warn('DB configured but neither Supabase nor Postgres responded at startup', {});
  }

  let handler;
  try {
    const handlerModule = await import(handlerUrl);
    handler = handlerModule.handler;
  } catch (err) {
    log.err(err, { context: 'SvelteKit handler not found. Build frontend with: cd frontend && npm run build' });
    process.exit(1);
  }

  app.use(handler);

  app.listen(PORT, () => {
    log.info(`Server started at ${new Date().toISOString()}`, { port: PORT });
    const db = getActive();
    if (db?.type === 'supabase') {
      db.client
        .from('server_logs')
        .select('id')
        .limit(1)
        .then(({ error }) => {
          if (error) log.err(error, { context: 'DB ping on startup' });
          else log.info('DB ping ok (Supabase)', { route: 'startup' });
        });
    } else if (db?.type === 'postgres') {
      db.client`SELECT 1 AS n`
        .then(() => log.info('DB ping ok (Postgres)', { route: 'startup' }))
        .catch((err) => log.err(err, { context: 'DB ping on startup' }));
    } else {
      log.warn('No active DB; set SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY or DATABASE_URL', {});
    }
  });
}

start().catch((err) => {
  log.err(err, { context: 'Server failed to start' });
  process.exit(1);
});
