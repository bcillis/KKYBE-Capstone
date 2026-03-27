-- Server logs table for custom app logging (console + DB).
-- Used by backend log.js; not linked in UI (hidden /logs page only).
CREATE TABLE IF NOT EXISTS server_logs (
  id BIGSERIAL PRIMARY KEY,
  level TEXT NOT NULL,
  message TEXT NOT NULL,
  meta JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_server_logs_created_at ON server_logs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_server_logs_level ON server_logs (level);
