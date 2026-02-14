<script lang="ts">
  export let title = "";
  export let subtitle = "";
  export let className = "";
</script>

<section
  class={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}
>
  {#if title}
    <header class="mb-4">
      <h2 class="text-base font-semibold text-slate-900">{title}</h2>
      {#if subtitle}
        <p class="mt-1 text-sm text-slate-600">{subtitle}</p>
      {/if}
    </header>
  {/if}
  <slot />
</section>
