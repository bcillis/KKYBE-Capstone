/**
 * Ensures required tables exist on startup. Run on every server start.
 * Add new tables here when you add features that need them (CREATE TABLE IF NOT EXISTS).
 * @param {import('postgres').Sql} sql - Postgres client from db.js
 */
async function ensureSchema(sql) {
  if (!sql) return;

  await sql`
    CREATE TABLE IF NOT EXISTS server_logs (
      id BIGSERIAL PRIMARY KEY,
      level TEXT NOT NULL,
      message TEXT NOT NULL,
      meta JSONB,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
  `;
  await sql`CREATE INDEX IF NOT EXISTS idx_server_logs_created_at ON server_logs (created_at DESC)`;
  await sql`CREATE INDEX IF NOT EXISTS idx_server_logs_level ON server_logs (level)`;

  // Metrics from experiment runs (baseline vs durable_metadata)
  await sql`
    CREATE TABLE IF NOT EXISTS logs (
      id BIGSERIAL PRIMARY KEY,
      experiment_id BIGINT,
      scenario TEXT NOT NULL,
      request_count NUMERIC NOT NULL DEFAULT 0,
      latency_ms NUMERIC NOT NULL DEFAULT 0,
      recovery_time_ms NUMERIC NOT NULL DEFAULT 0,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
  `;
  // Add columns if table already existed with an older schema (e.g. Supabase created before these columns)
  await sql`ALTER TABLE logs ADD COLUMN IF NOT EXISTS experiment_id BIGINT`;
  await sql`ALTER TABLE logs ADD COLUMN IF NOT EXISTS latency_ms NUMERIC NOT NULL DEFAULT 0`;
  await sql`ALTER TABLE logs ADD COLUMN IF NOT EXISTS recovery_time_ms NUMERIC NOT NULL DEFAULT 0`;
  await sql`CREATE INDEX IF NOT EXISTS idx_logs_experiment_id ON logs (experiment_id)`;
  await sql`CREATE INDEX IF NOT EXISTS idx_logs_created_at ON logs (created_at DESC)`;

  // Workers: VM/laptop/cluster that run the test harness
  await sql`
    CREATE TABLE IF NOT EXISTS workers (
      id BIGSERIAL PRIMARY KEY,
      token TEXT NOT NULL UNIQUE,
      name TEXT,
      last_heartbeat_at TIMESTAMPTZ,
      status TEXT NOT NULL DEFAULT 'offline',
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
  `;
  await sql`CREATE INDEX IF NOT EXISTS idx_workers_token ON workers (token)`;
  await sql`CREATE INDEX IF NOT EXISTS idx_workers_last_heartbeat ON workers (last_heartbeat_at DESC)`;

  // Experiment queue: pending -> running -> completed/failed
  await sql`
    CREATE TABLE IF NOT EXISTS experiment_queue (
      id BIGSERIAL PRIMARY KEY,
      worker_id BIGINT REFERENCES workers(id),
      plugin TEXT NOT NULL,
      config JSONB DEFAULT '{}',
      status TEXT NOT NULL DEFAULT 'pending',
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
      started_at TIMESTAMPTZ,
      completed_at TIMESTAMPTZ,
      result JSONB,
      error_message TEXT
    )
  `;
  await sql`CREATE INDEX IF NOT EXISTS idx_experiment_queue_status ON experiment_queue (status)`;
  await sql`CREATE INDEX IF NOT EXISTS idx_experiment_queue_created_at ON experiment_queue (created_at DESC)`;

  // Logs from registered workers (visible on the website)
  await sql`
    CREATE TABLE IF NOT EXISTS worker_logs (
      id BIGSERIAL PRIMARY KEY,
      worker_id BIGINT NOT NULL REFERENCES workers(id),
      level TEXT NOT NULL DEFAULT 'info',
      message TEXT NOT NULL,
      meta JSONB,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    )
  `;
  await sql`CREATE INDEX IF NOT EXISTS idx_worker_logs_worker_id ON worker_logs (worker_id)`;
  await sql`CREATE INDEX IF NOT EXISTS idx_worker_logs_created_at ON worker_logs (created_at DESC)`;
}

module.exports = { ensureSchema };
