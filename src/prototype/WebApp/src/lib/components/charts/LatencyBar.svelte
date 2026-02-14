<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import ChartCanvas from "./ChartCanvas.svelte";

  export let experiments: ExperimentWithDerived[] = [];

  const data = {
    labels: ["p50", "p95", "p99"],
    datasets: experiments.map((exp, index) => {
      const colors = ["#0891b2", "#7c3aed", "#2563eb"];
      return {
        label: exp.name,
        data: [exp.latency.p50, exp.latency.p95, exp.latency.p99],
        backgroundColor: colors[index % colors.length],
      };
    }),
  };

  const options = {
    maintainAspectRatio: false,
    responsive: true,
    plugins: {
      legend: { position: "bottom" as const },
    },
    scales: {
      y: {
        title: { display: true, text: "Milliseconds" },
      },
    },
  };
</script>

<ChartCanvas type="bar" {data} {options} />
