-- Logs from registered workers (visible on the website)
CREATE TABLE IF NOT EXISTS worker_logs (
  id BIGSERIAL PRIMARY KEY,
  worker_id BIGINT NOT NULL REFERENCES workers(id),
  level TEXT NOT NULL DEFAULT 'info',
  message TEXT NOT NULL,
  meta JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_worker_logs_worker_id ON worker_logs (worker_id);
CREATE INDEX IF NOT EXISTS idx_worker_logs_created_at ON worker_logs (created_at DESC);
