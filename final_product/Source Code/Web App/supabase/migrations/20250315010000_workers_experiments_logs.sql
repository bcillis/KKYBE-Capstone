-- Workers: VM/laptop/cluster that run the test harness and poll for experiments
CREATE TABLE IF NOT EXISTS workers (
  id BIGSERIAL PRIMARY KEY,
  token TEXT NOT NULL UNIQUE,
  name TEXT,
  last_heartbeat_at TIMESTAMPTZ,
  status TEXT NOT NULL DEFAULT 'offline',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_workers_token ON workers (token);
CREATE INDEX IF NOT EXISTS idx_workers_last_heartbeat ON workers (last_heartbeat_at DESC);

-- Experiment queue: pending -> running -> completed/failed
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
);
CREATE INDEX IF NOT EXISTS idx_experiment_queue_status ON experiment_queue (status);
CREATE INDEX IF NOT EXISTS idx_experiment_queue_created_at ON experiment_queue (created_at DESC);

-- Metrics table (logs): create only if not present (e.g. if you already renamed simulated_logs to logs, skip create)
-- Columns expected by metrics API: scenario, request_count, latency_ms, recovery_time_ms
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema = 'public' AND table_name = 'logs') THEN
    CREATE TABLE logs (
      id BIGSERIAL PRIMARY KEY,
      experiment_id BIGINT,
      scenario TEXT NOT NULL,
      request_count NUMERIC NOT NULL DEFAULT 0,
      latency_ms NUMERIC NOT NULL DEFAULT 0,
      recovery_time_ms NUMERIC NOT NULL DEFAULT 0,
      created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
    );
    CREATE INDEX idx_logs_experiment_id ON logs (experiment_id);
    CREATE INDEX idx_logs_created_at ON logs (created_at DESC);
  ELSE
    -- Add experiment_id if table existed from rename (simulated_logs -> logs)
    IF NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'logs' AND column_name = 'experiment_id') THEN
      ALTER TABLE logs ADD COLUMN experiment_id BIGINT;
      CREATE INDEX IF NOT EXISTS idx_logs_experiment_id ON logs (experiment_id);
    END IF;
  END IF;
END $$;
