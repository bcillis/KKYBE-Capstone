<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import ChartCanvas from "./ChartCanvas.svelte";

  export let experiments: ExperimentWithDerived[] = [];
  export let yKey: "p99" | "recovery_p95" = "p99";
  export let yLabel = "p99 latency (ms)";

  const colors = ["#06b6d4", "#8b5cf6", "#2563eb"];

  const data = {
    datasets: experiments.map((exp, index) => ({
      label: exp.name,
      data: [
        {
          x: exp.derived.estimated_monthly_cost_usd,
          y: yKey === "p99" ? exp.latency.p99 : exp.derived.recovery_p95,
        },
      ],
      pointRadius: 7,
      pointHoverRadius: 9,
      backgroundColor: colors[index % colors.length],
    })),
  };

  const options = {
    maintainAspectRatio: false,
    responsive: true,
    plugins: {
      legend: { position: "bottom" as const },
    },
    scales: {
      x: { title: { display: true, text: "Estimated Monthly Cost (USD)" } },
      y: { title: { display: true, text: yLabel } },
    },
  };
</script>

<ChartCanvas type="scatter" {data} {options} />
