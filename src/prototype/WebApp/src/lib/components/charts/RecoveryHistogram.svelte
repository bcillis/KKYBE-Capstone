<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import ChartCanvas from "./ChartCanvas.svelte";

  export let experiments: ExperimentWithDerived[] = [];

  const toHistogram = (
    samples: number[],
    min: number,
    max: number,
    bins = 8,
  ): { labels: string[]; values: number[] } => {
    if (!samples.length) return { labels: [], values: new Array(bins).fill(0) };
    const width = Math.max(1, Math.ceil((max - min) / bins));

    const bucketCounts = new Array(bins).fill(0);
    for (const sample of samples) {
      const index = Math.min(bins - 1, Math.floor((sample - min) / width));
      bucketCounts[index] += 1;
    }

    const labels = bucketCounts.map((_, index) => {
      const start = min + index * width;
      const end = start + width - 1;
      return `${start}-${end} ms`;
    });

    return { labels, values: bucketCounts };
  };

  const allSamples = experiments.flatMap((exp) => exp.recovery.samples);
  const globalMin = allSamples.length ? Math.min(...allSamples) : 0;
  const globalMax = allSamples.length ? Math.max(...allSamples) : 1;
  const labels = toHistogram(allSamples, globalMin, globalMax).labels;

  const data = {
    labels,
    datasets: experiments.map((exp, index) => {
      const color = ["#06b6d4", "#8b5cf6", "#2563eb"][index % 3];
      const histogram = toHistogram(exp.recovery.samples, globalMin, globalMax);
      return {
        label: exp.name,
        data: histogram.values,
        backgroundColor: color,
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
      y: { title: { display: true, text: "Sample Count" } },
    },
  };
</script>

<ChartCanvas type="bar" {data} {options} />
