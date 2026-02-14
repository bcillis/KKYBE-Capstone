import type { DerivedMetrics, Experiment, ExperimentWithDerived } from '$lib/types/metrics';

const PRICING = {
  storage_per_gb_month: 0.023,
  get_like_per_1000: 0.0004,
  put_per_1000: 0.005
} as const;

const BYTES_IN_GB = 1024 ** 3;

const percentile = (values: number[], p: number): number => {
  if (!values.length) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.ceil((p / 100) * sorted.length) - 1;
  return sorted[Math.max(0, Math.min(index, sorted.length - 1))];
};

export const computeDerivedMetrics = (experiment: Experiment): DerivedMetrics => {
  const total_object_store_bytes =
    experiment.metrics.bytes_uploaded + experiment.metrics.bytes_downloaded;

  const read_amplification =
    experiment.logical_bytes_read > 0
      ? experiment.metrics.bytes_downloaded / experiment.logical_bytes_read
      : 0;

  const storage_gb = total_object_store_bytes / BYTES_IN_GB;
  const get_like_requests =
    experiment.metrics.get_count + experiment.metrics.head_count + experiment.metrics.list_count;

  const estimated_monthly_cost_usd =
    storage_gb * PRICING.storage_per_gb_month +
    (get_like_requests / 1000) * PRICING.get_like_per_1000 +
    (experiment.metrics.put_count / 1000) * PRICING.put_per_1000;

  const recovery_p95 = percentile(experiment.recovery.samples, 95);

  return {
    total_object_store_bytes,
    read_amplification,
    estimated_monthly_cost_usd,
    recovery_p95
  };
};

export const withDerivedMetrics = (experiments: Experiment[]): ExperimentWithDerived[] => {
  return experiments.map((experiment) => ({
    ...experiment,
    derived: computeDerivedMetrics(experiment)
  }));
};

export const formatBytes = (bytes: number): string => {
  const units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB'];
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(unitIndex <= 1 ? 0 : 2)} ${units[unitIndex]}`;
};

export const formatCount = (value: number): string => new Intl.NumberFormat('en-US').format(value);

export const formatMs = (value: number): string => `${value.toFixed(1)} ms`;

export const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  }).format(value);
