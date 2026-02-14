export type ExperimentId = 'baseline' | 'durable_metadata' | 'broker_independent';

export interface ObjectStoreMetrics {
  bytes_downloaded: number;
  bytes_uploaded: number;
  get_count: number;
  put_count: number;
  head_count: number;
  list_count: number;
  delete_count: number;
}

export interface LatencyMetrics {
  p50: number;
  p95: number;
  p99: number;
}

export interface RecoveryMetrics {
  samples: number[];
}

export interface Experiment {
  id: ExperimentId;
  name: string;
  description: string;
  metrics: ObjectStoreMetrics;
  latency: LatencyMetrics;
  recovery: RecoveryMetrics;
  logical_bytes_read: number;
}

export interface DerivedMetrics {
  total_object_store_bytes: number;
  read_amplification: number;
  estimated_monthly_cost_usd: number;
  recovery_p95: number;
}

export interface ExperimentWithDerived extends Experiment {
  derived: DerivedMetrics;
}
