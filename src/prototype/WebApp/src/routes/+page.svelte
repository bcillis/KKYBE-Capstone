<script lang="ts">
  import BytesStackedBar from "$lib/components/charts/BytesStackedBar.svelte";
  import LatencyBar from "$lib/components/charts/LatencyBar.svelte";
  import RecoveryHistogram from "$lib/components/charts/RecoveryHistogram.svelte";
  import RequestCountBar from "$lib/components/charts/RequestCountBar.svelte";
  import TradeoffScatter from "$lib/components/charts/TradeoffScatter.svelte";
  import ComparisonTable from "$lib/components/ComparisonTable.svelte";
  import ExperimentSelector from "$lib/components/ExperimentSelector.svelte";
  import Card from "$lib/components/ui/Card.svelte";
  import { mockExperiments } from "$lib/data/mockExperiments";
  import {
    formatBytes,
    formatCurrency,
    withDerivedMetrics,
  } from "$lib/utils/derivedMetrics";

  const experiments = withDerivedMetrics(mockExperiments);

  let selectedIds: string[] = [
    "baseline",
    "durable_metadata",
    "broker_independent",
  ];
  let hiddenIds: string[] = [];

  const toggleSelect = (id: string) => {
    if (selectedIds.includes(id)) {
      selectedIds = selectedIds.filter((x) => x !== id);
      hiddenIds = hiddenIds.filter((x) => x !== id);
      return;
    }
    if (selectedIds.length >= 3) return;
    selectedIds = [...selectedIds, id];
  };

  const toggleVisibility = (id: string) => {
    hiddenIds = hiddenIds.includes(id)
      ? hiddenIds.filter((x) => x !== id)
      : [...hiddenIds, id];
  };

  $: selectedExperiments = experiments.filter((exp) =>
    selectedIds.includes(exp.id),
  );
  $: visibleExperiments = selectedExperiments.filter(
    (exp) => !hiddenIds.includes(exp.id),
  );

  $: totalMonthlyCost = visibleExperiments.reduce(
    (sum, exp) => sum + exp.derived.estimated_monthly_cost_usd,
    0,
  );
  $: totalTransferredBytes = visibleExperiments.reduce(
    (sum, exp) => sum + exp.derived.total_object_store_bytes,
    0,
  );
</script>

<main class="mx-auto w-full max-w-7xl space-y-6 px-4 py-8 md:px-8">
  <section class="space-y-2">
    <h1 class="text-2xl font-semibold text-slate-900 md:text-3xl">
      Tiered Storage Benchmark Comparison Dashboard
    </h1>
    <p class="max-w-4xl text-sm text-slate-600 md:text-base">
      Compare baseline broker-coupled tiered storage, durable metadata caching,
      and broker-independent remote reads using authoritative object-store
      metrics sourced from S3 access log semantics.
    </p>
  </section>

  <ExperimentSelector
    {experiments}
    {selectedIds}
    {hiddenIds}
    onToggleSelect={toggleSelect}
    onToggleVisibility={toggleVisibility}
  />

  <section class="grid gap-4 md:grid-cols-3">
    <Card title="Visible Experiments">
      <p class="text-2xl font-semibold text-slate-900">
        {visibleExperiments.length}
      </p>
      <p class="mt-1 text-sm text-slate-600">
        Used in charts and comparison table
      </p>
    </Card>
    <Card title="Aggregate Estimated Cost">
      <p class="text-2xl font-semibold text-slate-900">
        {formatCurrency(totalMonthlyCost)}
      </p>
      <p class="mt-1 text-sm text-slate-600">
        Combined monthly estimate of visible options
      </p>
    </Card>
    <Card title="Aggregate Object-Store Bytes">
      <p class="text-2xl font-semibold text-slate-900">
        {formatBytes(totalTransferredBytes)}
      </p>
      <p class="mt-1 text-sm text-slate-600">
        Bytes uploaded + downloaded across visible options
      </p>
    </Card>
  </section>

  {#if visibleExperiments.length > 0}
    <ComparisonTable experiments={visibleExperiments} />

    <section class="grid gap-4 lg:grid-cols-2">
      <Card title="Cost Decomposition: Upload vs Download Bytes">
        <BytesStackedBar experiments={visibleExperiments} />
      </Card>
      <Card title="Object-Store Request Counts">
        <RequestCountBar experiments={visibleExperiments} />
      </Card>
      <Card title="Latency Percentiles (p50/p95/p99)">
        <LatencyBar experiments={visibleExperiments} />
      </Card>
      <Card title="Recovery Latency Distribution">
        <RecoveryHistogram experiments={visibleExperiments} />
      </Card>
      <Card title="Tradeoff Scatter: Cost vs p99">
        <TradeoffScatter
          experiments={visibleExperiments}
          yKey="p99"
          yLabel="p99 latency (ms)"
        />
      </Card>
      <Card title="Tradeoff Scatter: Cost vs Recovery p95">
        <TradeoffScatter
          experiments={visibleExperiments}
          yKey="recovery_p95"
          yLabel="Recovery p95 latency (ms)"
        />
      </Card>
    </section>
  {:else}
    <Card title="No visible experiments">
      <p class="text-sm text-slate-600">
        Select at least one experiment and enable visibility to render
        comparison outputs.
      </p>
    </Card>
  {/if}
</main>
