<script lang="ts">
  export let label: string;
  export let hint: string;
</script>

<span class="inline-flex items-center gap-1">
  <span>{label}</span>
  <span
    class="inline-flex h-4 w-4 cursor-help items-center justify-center rounded-full bg-slate-100 text-[10px] font-semibold text-slate-500"
    title={hint}
    aria-label={hint}>?</span
  >
</span>
