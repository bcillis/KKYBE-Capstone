<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import Badge from "$lib/components/ui/Badge.svelte";
  import Card from "$lib/components/ui/Card.svelte";
  import MetricHint from "$lib/components/ui/MetricHint.svelte";
  import {
    formatBytes,
    formatCount,
    formatCurrency,
    formatMs,
  } from "$lib/utils/derivedMetrics";

  export let experiments: ExperimentWithDerived[] = [];

  $: lowestCost = Math.min(
    ...experiments.map((e) => e.derived.estimated_monthly_cost_usd),
  );
  $: lowestP99 = Math.min(...experiments.map((e) => e.latency.p99));
  $: bestRecovery = Math.min(...experiments.map((e) => e.derived.recovery_p95));

  const metricHints = {
    bytes_downloaded: "Sum of bytes sent by object store for GET requests.",
    bytes_uploaded: "Sum of bytes received for successful PUT requests.",
    get_count: "Number of GET attempts. Retries are included.",
    put_count: "Number of PUT attempts. Retries are included.",
    head_count: "Number of HEAD attempts.",
    list_count: "Number of LIST attempts.",
    delete_count: "Number of DELETE attempts.",
    p99: "99th percentile end-to-end read latency.",
    recovery: "95th percentile recovery duration from sampled events.",
  };
</script>

<Card
  title="Comparison Table"
  subtitle="Authoritative object-store cost metrics and latency metrics"
>
  <div class="overflow-x-auto">
    <table class="min-w-full border-collapse text-left text-sm">
      <thead>
        <tr
          class="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500"
        >
          <th class="py-2 pr-3">Experiment</th>
          <th class="py-2 pr-3"
            ><MetricHint
              label="Bytes Down"
              hint={metricHints.bytes_downloaded}
            /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint
              label="Bytes Up"
              hint={metricHints.bytes_uploaded}
            /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="GETs" hint={metricHints.get_count} /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="PUTs" hint={metricHints.put_count} /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="HEAD" hint={metricHints.head_count} /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="LIST" hint={metricHints.list_count} /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="DELETE" hint={metricHints.delete_count} /></th
          >
          <th class="py-2 pr-3">p50</th>
          <th class="py-2 pr-3">p95</th>
          <th class="py-2 pr-3"
            ><MetricHint label="p99" hint={metricHints.p99} /></th
          >
          <th class="py-2 pr-3"
            ><MetricHint label="Recovery p95" hint={metricHints.recovery} /></th
          >
          <th class="py-2 pr-3">Estimated Monthly Cost</th>
        </tr>
      </thead>
      <tbody>
        {#each experiments as exp}
          <tr class="border-b border-slate-100 align-top">
            <td class="py-3 pr-3">
              <div class="font-medium text-slate-900">{exp.name}</div>
              <div class="mt-1 text-xs text-slate-500">
                Total Object Bytes: {formatBytes(
                  exp.derived.total_object_store_bytes,
                )}
              </div>
              <div class="mt-1 text-xs text-slate-500">
                Read Amplification: {exp.derived.read_amplification.toFixed(2)}x
              </div>
            </td>
            <td class="py-3 pr-3"
              >{formatBytes(exp.metrics.bytes_downloaded)}</td
            >
            <td class="py-3 pr-3">{formatBytes(exp.metrics.bytes_uploaded)}</td>
            <td class="py-3 pr-3">{formatCount(exp.metrics.get_count)}</td>
            <td class="py-3 pr-3">{formatCount(exp.metrics.put_count)}</td>
            <td class="py-3 pr-3">{formatCount(exp.metrics.head_count)}</td>
            <td class="py-3 pr-3">{formatCount(exp.metrics.list_count)}</td>
            <td class="py-3 pr-3">{formatCount(exp.metrics.delete_count)}</td>
            <td class="py-3 pr-3">{formatMs(exp.latency.p50)}</td>
            <td class="py-3 pr-3">{formatMs(exp.latency.p95)}</td>
            <td class="py-3 pr-3">
              <div class="flex items-center gap-2">
                {formatMs(exp.latency.p99)}
                {#if exp.latency.p99 === lowestP99}
                  <Badge tone="blue" text="Lowest p99" />
                {/if}
              </div>
            </td>
            <td class="py-3 pr-3">
              <div class="flex items-center gap-2">
                {formatMs(exp.derived.recovery_p95)}
                {#if exp.derived.recovery_p95 === bestRecovery}
                  <Badge tone="purple" text="Best recovery" />
                {/if}
              </div>
            </td>
            <td class="py-3 pr-3">
              <div class="flex items-center gap-2">
                {formatCurrency(exp.derived.estimated_monthly_cost_usd)}
                {#if exp.derived.estimated_monthly_cost_usd === lowestCost}
                  <Badge tone="green" text="Lowest cost" />
                {/if}
              </div>
            </td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</Card>
