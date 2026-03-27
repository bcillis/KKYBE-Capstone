<script lang="ts">
	import { onMount } from "svelte";
	import { goto } from "$app/navigation";
	import { toast } from "svelte-sonner";
	import { apiUrl } from "$lib/api";
	import * as Card from "$lib/components/ui/card";
	import { Button } from "$lib/components/ui/button";
	import { Badge } from "$lib/components/ui/badge";

	type Plugin = "baseline" | "durable_metadata";
	type Workload = "super_mini" | "medium" | "high";
	type Experiment = {
		id: number;
		worker_id: number | null;
		plugin: string;
		config: Record<string, unknown>;
		status: string;
		created_at: string;
		started_at: string | null;
		completed_at: string | null;
		result: Record<string, unknown> | null;
		error_message: string | null;
	};

	let plugin: Plugin = "baseline";
	let workload: Workload = "medium";
	let brokerRestarts = 1;
	let experiments: Experiment[] = [];
	let loading = true;
	let creating = false;
	let cancellingId: number | null = null;

	async function fetchExperiments() {
		try {
			const res = await fetch(apiUrl("/api/experiments?limit=50"));
			if (!res.ok) {
				const err = await res.json().catch(() => ({})) as { error?: string; hint?: string };
				toast.error(err.error || "Could not load experiments", err.hint ? { description: err.hint } : {});
				experiments = [];
				return;
			}
			experiments = (await res.json()) as Experiment[];
		} catch (e) {
			console.error(e);
			toast.error("Could not load experiments");
			experiments = [];
		} finally {
			loading = false;
		}
	}

	async function createExperiment() {
		creating = true;
		try {
			const res = await fetch(apiUrl("/api/experiments"), {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({
					plugin,
					config: {
						workload,
						broker_restarts: Math.max(0, Math.min(20, Math.floor(Number(brokerRestarts)) || 1)),
					},
				}),
			});
			if (!res.ok) {
				const err = await res.json().catch(() => ({})) as { error?: string; hint?: string };
				toast.error(err.error || "Failed to create experiment", err.hint ? { description: err.hint } : {});
				creating = false;
				return;
			}
			const data = (await res.json()) as Experiment;
			toast.success("Experiment queued", {
				description: `ID ${data.id} (${data.plugin}) — a worker will pick it up.`,
			});
			await fetchExperiments();
		} catch (e) {
			toast.error(e instanceof Error ? e.message : "Could not queue experiment");
		} finally {
			creating = false;
		}
	}

	async function cancelExperiment(id: number) {
		cancellingId = id;
		try {
			const res = await fetch(apiUrl(`/api/experiments/${id}`), { method: "DELETE" });
			if (!res.ok) {
				const err = await res.json().catch(() => ({})) as { error?: string; hint?: string };
				toast.error(err.error || "Failed to cancel", err.hint ? { description: err.hint } : {});
				cancellingId = null;
				return;
			}
			toast.success("Experiment cancelled");
			await fetchExperiments();
		} catch (e) {
			toast.error(e instanceof Error ? e.message : "Could not cancel");
		} finally {
			cancellingId = null;
		}
	}

	function statusBadge(status: string) {
		const map: Record<string, { variant: "default" | "secondary" | "destructive" | "outline"; label: string }> = {
			pending: { variant: "secondary", label: "Pending" },
			running: { variant: "default", label: "Running" },
			completed: { variant: "outline", label: "Completed" },
			failed: { variant: "destructive", label: "Failed" },
			cancelled: { variant: "outline", label: "Cancelled" },
		};
		const c = map[status] || { variant: "outline" as const, label: status };
		return c;
	}

	function formatDate(iso: string | null) {
		if (!iso) return "—";
		try {
			return new Date(iso).toLocaleString();
		} catch {
			return iso;
		}
	}

	onMount(() => {
		fetchExperiments();
	});
</script>

<main class="mx-auto w-full max-w-6xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
	<header class="animate-fade-up">
		<h2 class="font-display text-[28px] font-bold tracking-tight text-white">Experiments</h2>
		<p class="mt-1 text-[15px] text-muted-foreground">
			Queue experiments with the test harness. Select a plugin and run; workers will pick jobs from the queue.
		</p>
	</header>

	<section class="animate-fade-up delay-2">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Queue an experiment</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Choose the remote-storage plugin. The harness will run baseline (Aiven-style) or durable_metadata (our implementation).
				</Card.Description>
			</Card.Header>
			<Card.Content class="flex flex-wrap items-end gap-4">
				<div class="flex flex-col gap-2">
					<label for="plugin" class="text-[12px] font-medium text-muted-foreground">Plugin</label>
					<select
						id="plugin"
						bind:value={plugin}
						class="h-9 rounded-md border border-input bg-background px-3 py-1 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
					>
						<option value="baseline">Baseline (Aiven-style)</option>
						<option value="durable_metadata">Durable metadata</option>
					</select>
				</div>
				<div class="flex flex-col gap-2">
					<label for="workload" class="text-[12px] font-medium text-muted-foreground">Workload</label>
					<select
						id="workload"
						bind:value={workload}
						class="h-9 rounded-md border border-input bg-background px-3 py-1 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
					>
						<option value="super_mini">Super mini (~1 min)</option>
						<option value="medium">Medium</option>
						<option value="high">High</option>
					</select>
				</div>
				<div class="flex flex-col gap-2">
					<label for="broker_restarts" class="text-[12px] font-medium text-muted-foreground">Broker restarts</label>
					<input
						id="broker_restarts"
						type="number"
						min="0"
						max="20"
						bind:value={brokerRestarts}
						class="h-9 w-20 rounded-md border border-input bg-background px-3 py-1 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
					/>
				</div>
				<Button onclick={createExperiment} disabled={creating}>
					{#if creating}
						<span class="mr-1.5 inline-block h-3 w-3 animate-spin rounded-full border-2 border-primary-foreground/30 border-t-primary-foreground"></span>
					{/if}
					Queue experiment
				</Button>
			</Card.Content>
		</Card.Root>
	</section>

	<section class="animate-fade-up delay-3">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Queue</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Pending jobs run when a worker polls; completed and failed runs stay for reference. Metrics from completed runs appear on the Metrics page.
				</Card.Description>
			</Card.Header>
			<Card.Content>
				{#if loading}
					<p class="py-6 text-center text-muted-foreground">Loading…</p>
				{:else if experiments.length === 0}
					<p class="py-6 text-center text-muted-foreground">No experiments yet. Queue one above.</p>
				{:else}
					<div class="overflow-x-auto">
						<table class="w-full text-left text-sm">
							<thead>
								<tr class="border-b border-border text-muted-foreground">
									<th class="pb-2 pr-4 font-medium">ID</th>
									<th class="pb-2 pr-4 font-medium">Plugin</th>
									<th class="pb-2 pr-4 font-medium">Status</th>
									<th class="pb-2 pr-4 font-medium">Created</th>
									<th class="pb-2 pr-4 font-medium">Started</th>
									<th class="pb-2 pr-4 font-medium">Completed</th>
									<th class="pb-2 pr-4 font-medium">Actions</th>
								</tr>
							</thead>
							<tbody>
								{#each experiments as ex (ex.id)}
									{@const b = statusBadge(ex.status)}
									<tr
										class="border-b border-border/60 {ex.status === 'completed' ? 'cursor-pointer hover:bg-muted/50' : ''}"
										role={ex.status === 'completed' ? 'link' : undefined}
										onclick={ex.status === 'completed' ? () => goto(`/metrics?experiment_id=${ex.id}`) : undefined}
									>
										<td class="py-3 pr-4 font-mono text-[13px]">{ex.id}</td>
										<td class="py-3 pr-4">{ex.plugin}</td>
										<td class="py-3 pr-4">
											<Badge variant={b.variant}>{b.label}</Badge>
										</td>
										<td class="py-3 pr-4 text-muted-foreground">{formatDate(ex.created_at)}</td>
										<td class="py-3 pr-4 text-muted-foreground">{formatDate(ex.started_at)}</td>
										<td class="py-3 pr-4 text-muted-foreground">{formatDate(ex.completed_at)}</td>
										<td class="py-3 pr-4" onclick={(e) => ex.status === 'completed' && e.stopPropagation()}>
											{#if ex.status === "pending"}
												<Button
													variant="ghost"
													size="sm"
													disabled={cancellingId === ex.id}
													onclick={() => cancelExperiment(ex.id)}
												>
													{#if cancellingId === ex.id}
														<span class="mr-1 inline-block h-2.5 w-2.5 animate-spin rounded-full border-2 border-current border-t-transparent"></span>
													{/if}
													Cancel
												</Button>
											{:else if ex.status === "completed"}
												<a
													href="/metrics?experiment_id={ex.id}"
													class="text-[13px] font-medium text-primary underline decoration-primary/50 hover:decoration-primary"
													onclick={(e) => e.stopPropagation()}
												>View metrics</a>
											{/if}
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			</Card.Content>
		</Card.Root>
	</section>
</main>
