<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import ChartCanvas from "./ChartCanvas.svelte";

  export let experiments: ExperimentWithDerived[] = [];

  const requestKinds = ["GET", "PUT", "HEAD", "LIST", "DELETE"];
  const palette = ["#0ea5e9", "#14b8a6", "#8b5cf6", "#eab308", "#f97316"];

  const data = {
    labels: requestKinds,
    datasets: experiments.map((exp, index) => ({
      label: exp.name,
      data: [
        exp.metrics.get_count,
        exp.metrics.put_count,
        exp.metrics.head_count,
        exp.metrics.list_count,
        exp.metrics.delete_count,
      ],
      backgroundColor: palette[index % palette.length],
    })),
  };

  const options = {
    maintainAspectRatio: false,
    responsive: true,
    plugins: {
      legend: { position: "bottom" as const },
    },
    scales: {
      y: {
        ticks: {
          callback: (value: string | number) =>
            `${(Number(value) / 1e6).toFixed(1)}M`,
        },
      },
    },
  };
</script>

<ChartCanvas type="bar" {data} {options} />
