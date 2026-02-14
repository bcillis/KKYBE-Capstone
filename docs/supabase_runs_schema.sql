-- Supabase/PostgreSQL schema for the `runs` table.
-- Source of Truth metrics: run_id (UUID), layout_type, run_start_time, run_end_time,
-- total_bytes_produced, total_bytes_consumed, fetch_latency percentiles, recovery_latency_ms,
-- producer_throughput_mb_s, consumer_throughput_mb_s.

CREATE TABLE IF NOT EXISTS runs (
    id BIGSERIAL PRIMARY KEY,
    run_id UUID NOT NULL UNIQUE,
    experiment_name TEXT NOT NULL,
    repetition INTEGER NOT NULL,
    layout_type TEXT,
    run_start_time TIMESTAMPTZ,
    run_end_time TIMESTAMPTZ,
    total_bytes_produced BIGINT,
    total_bytes_consumed BIGINT,
    message_size_bytes INTEGER,
    messages_sent INTEGER,
    messages_consumed INTEGER,
    producer_count INTEGER,
    consumer_count INTEGER,
    fetch_latency_p50_ms DOUBLE PRECISION,
    fetch_latency_p95_ms DOUBLE PRECISION,
    fetch_latency_p99_ms DOUBLE PRECISION,
    recovery_latency_ms DOUBLE PRECISION,
    producer_throughput_mb_s DOUBLE PRECISION,
    consumer_throughput_mb_s DOUBLE PRECISION,
    valid BOOLEAN DEFAULT true,
    invalid_reason TEXT,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Optional: index for querying by experiment or time
CREATE INDEX IF NOT EXISTS idx_runs_experiment_name ON runs(experiment_name);
CREATE INDEX IF NOT EXISTS idx_runs_run_start_time ON runs(run_start_time);
