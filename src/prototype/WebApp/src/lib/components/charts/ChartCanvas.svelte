<script lang="ts">
  import { onDestroy, onMount } from "svelte";
  import {
    Chart,
    type ChartConfiguration,
    type ChartData,
    type ChartOptions,
    type ChartType,
    registerables,
  } from "chart.js";

  Chart.register(...registerables);

  export let type: ChartType = "bar";
  export let data: ChartData = { labels: [], datasets: [] };
  export let options: ChartOptions = {};
  export let height = 260;

  let canvasEl: HTMLCanvasElement;
  let chart: Chart | null = null;

  const buildChart = () => {
    if (!canvasEl) return;
    const config: ChartConfiguration = { type, data, options };
    chart?.destroy();
    chart = new Chart(canvasEl, config);
  };

  onMount(buildChart);
  onDestroy(() => chart?.destroy());

  $: if (canvasEl) {
    buildChart();
  }
</script>

<div class="w-full" style={`height:${height}px`}>
  <canvas bind:this={canvasEl}></canvas>
</div>
