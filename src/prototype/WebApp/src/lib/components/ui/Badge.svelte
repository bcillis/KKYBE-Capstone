<script lang="ts">
  export let tone: "default" | "green" | "blue" | "purple" = "default";
  export let text = "";

  const toneClasses = {
    default: "bg-slate-100 text-slate-700 border-slate-200",
    green: "bg-emerald-50 text-emerald-700 border-emerald-200",
    blue: "bg-sky-50 text-sky-700 border-sky-200",
    purple: "bg-violet-50 text-violet-700 border-violet-200",
  };
</script>

<span
  class={`inline-flex rounded-full border px-2 py-0.5 text-xs font-medium ${toneClasses[tone]}`}
>
  {text}
</span>
