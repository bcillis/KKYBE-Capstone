<script lang="ts">
  import type { ExperimentWithDerived } from "$lib/types/metrics";
  import Card from "$lib/components/ui/Card.svelte";

  export let experiments: ExperimentWithDerived[] = [];
  export let selectedIds: string[] = [];
  export let hiddenIds: string[] = [];
  export let onToggleSelect: (id: string) => void;
  export let onToggleVisibility: (id: string) => void;

  $: maxSelected = selectedIds.length >= 3;
</script>

<Card
  title="Experiment Selector"
  subtitle="Compare up to 3 experiments. Baseline is selected by default for reference."
>
  <div class="grid gap-3 md:grid-cols-3">
    {#each experiments as experiment}
      <article class="rounded-lg border border-slate-200 p-3">
        <div class="flex items-start justify-between gap-2">
          <label class="flex items-start gap-2">
            <input
              type="checkbox"
              class="mt-1 h-4 w-4 accent-sky-600"
              checked={selectedIds.includes(experiment.id)}
              disabled={!selectedIds.includes(experiment.id) && maxSelected}
              on:change={() => onToggleSelect(experiment.id)}
            />
            <span>
              <span class="block text-sm font-semibold text-slate-900"
                >{experiment.name}</span
              >
              <span class="mt-1 block text-xs text-slate-600"
                >{experiment.description}</span
              >
            </span>
          </label>
        </div>

        {#if selectedIds.includes(experiment.id)}
          <div class="mt-3 border-t border-slate-100 pt-2">
            <label
              class="inline-flex items-center gap-2 text-xs text-slate-600"
            >
              <input
                type="checkbox"
                class="h-4 w-4 accent-sky-600"
                checked={!hiddenIds.includes(experiment.id)}
                on:change={() => onToggleVisibility(experiment.id)}
              />
              Visible in charts and table
            </label>
          </div>
        {/if}
      </article>
    {/each}
  </div>
</Card>
