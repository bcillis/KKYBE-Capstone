CREATE TABLE experiment_metrics (
    id BIGSERIAL PRIMARY KEY,
    experiment_id TEXT NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    bytes_downloaded BIGINT NOT NULL,
    bytes_uploaded BIGINT NOT NULL,
    get_count BIGINT NOT NULL,
    put_count BIGINT NOT NULL,
    head_count BIGINT NOT NULL,
    list_count BIGINT NOT NULL,
    delete_count BIGINT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_experiment_metrics_experiment_id ON experiment_metrics (experiment_id);
CREATE INDEX idx_experiment_metrics_start_time ON experiment_metrics (start_time);

