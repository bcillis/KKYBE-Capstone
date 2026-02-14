<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import ChartCanvas from "./ChartCanvas.svelte";

  export let experiments: ExperimentWithDerived[] = [];

  const data = {
    labels: experiments.map((x) => x.name),
    datasets: [
      {
        label: "Bytes Uploaded",
        data: experiments.map((x) => x.metrics.bytes_uploaded),
        backgroundColor: "#0ea5e9",
      },
      {
        label: "Bytes Downloaded",
        data: experiments.map((x) => x.metrics.bytes_downloaded),
        backgroundColor: "#6366f1",
      },
    ],
  };

  const options = {
    maintainAspectRatio: false,
    responsive: true,
    scales: {
      x: { stacked: true },
      y: {
        stacked: true,
        ticks: {
          callback: (value: string | number) =>
            `${(Number(value) / 1e9).toFixed(0)} GB`,
        },
      },
    },
    plugins: {
      legend: { position: "bottom" as const },
    },
  };
</script>

<ChartCanvas type="bar" {data} {options} />
