import type { Experiment } from '$lib/types/metrics';

export const mockExperiments: Experiment[] = [
  {
    id: 'baseline',
    name: 'Baseline (Broker-Coupled Tiered Storage)',
    description:
      'Cold read fetches metadata and segment data through broker; broker remains in critical read path.',
    metrics: {
      bytes_downloaded: 234_000_000_000,
      bytes_uploaded: 88_000_000_000,
      get_count: 7_100_000,
      put_count: 1_500_000,
      head_count: 2_400_000,
      list_count: 980_000,
      delete_count: 190_000
    },
    latency: {
      p50: 12.8,
      p95: 68.4,
      p99: 142.3
    },
    recovery: {
      samples: [98, 112, 126, 144, 160, 172, 189, 205, 219, 238, 261, 279, 302, 325, 349, 371]
    },
    logical_bytes_read: 186_000_000_000
  },
  {
    id: 'durable_metadata',
    name: 'Option A: Durable Metadata Cache',
    description:
      'Persists manifest/index metadata across restarts to reduce remote metadata fetches and HEAD/LIST amplification.',
    metrics: {
      bytes_downloaded: 210_000_000_000,
      bytes_uploaded: 89_500_000_000,
      get_count: 6_300_000,
      put_count: 1_550_000,
      head_count: 690_000,
      list_count: 240_000,
      delete_count: 193_000
    },
    latency: {
      p50: 11.6,
      p95: 57.1,
      p99: 128.9
    },
    recovery: {
      samples: [79, 91, 104, 118, 132, 146, 159, 174, 188, 201, 218, 233, 246, 263, 281, 299]
    },
    logical_bytes_read: 188_000_000_000
  },
  {
    id: 'broker_independent',
    name: 'Broker-Independent Remote Read',
    description:
      'Clients fetch offloaded segment data directly from object store, reducing broker critical-path pressure.',
    metrics: {
      bytes_downloaded: 242_000_000_000,
      bytes_uploaded: 86_500_000_000,
      get_count: 8_400_000,
      put_count: 1_420_000,
      head_count: 1_160_000,
      list_count: 390_000,
      delete_count: 184_000
    },
    latency: {
      p50: 10.2,
      p95: 50.6,
      p99: 119.4
    },
    recovery: {
      samples: [54, 62, 71, 79, 88, 97, 106, 115, 124, 132, 143, 152, 164, 175, 188, 201]
    },
    logical_bytes_read: 194_000_000_000
  }
];
