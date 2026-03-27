<script lang="ts">
	import { onMount } from 'svelte';

	// Client-side fallback if server redirect didn't run (e.g. client nav)
	onMount(() => {
		window.location.replace('/#demo');
	});
</script>

<p class="p-8 text-slate-600">Redirecting to demo…</p>
