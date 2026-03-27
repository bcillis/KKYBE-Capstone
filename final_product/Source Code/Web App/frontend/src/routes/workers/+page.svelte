<script lang="ts">
	import { onDestroy, onMount, tick } from "svelte";
	import { toast } from "svelte-sonner";
	import { apiUrl } from "$lib/api";
	import * as Card from "$lib/components/ui/card";
	import { Button } from "$lib/components/ui/button";
	import { Badge } from "$lib/components/ui/badge";

	type Worker = {
		id: number;
		token: string;
		name: string | null;
		last_heartbeat_at: string | null;
		status: string;
		created_at: string;
	};

	type WorkerLog = {
		id: number;
		worker_id: number;
		level: string;
		message: string;
		meta: Record<string, unknown> | null;
		created_at: string;
	};

	let workers: Worker[] = [];
	let workerLogs: WorkerLog[] = [];
	let logsLoading = false;
	let selectedWorkerId: number | string = "";
	let loading = true;
	let registering = false;
	let newWorker: Worker | null = null;
	let showToken = false;
	let workerName = "";
	let apiOrigin = "";
	let lastLogsRefreshAt = "";
	const LOG_REFRESH_MS = 2500;
	const WORKERS_REFRESH_MS = 5000;
	let logsRefreshTimer: ReturnType<typeof setInterval> | null = null;
	let workersRefreshTimer: ReturnType<typeof setInterval> | null = null;
	let logsContainerEl: HTMLDivElement | null = null;
	let previousTopLogId: number | null = null;
	let incomingLogsCount = 0;
	let incomingPulse = false;
	let incomingPulseTimer: ReturnType<typeof setTimeout> | null = null;

	function showIncomingLogs(count: number) {
		incomingLogsCount = count;
		incomingPulse = true;
		if (incomingPulseTimer) clearTimeout(incomingPulseTimer);
		incomingPulseTimer = setTimeout(() => {
			incomingPulse = false;
			incomingLogsCount = 0;
		}, 3000);
	}

	async function jumpToNewest(smooth = true) {
		await tick();
		if (!logsContainerEl) return;
		logsContainerEl.scrollTo({ top: 0, behavior: smooth ? "smooth" : "auto" });
	}

	async function fetchWorkers(silent = false) {
		try {
			const res = await fetch(apiUrl("/api/workers"));
			if (!res.ok) {
				const err = await res.json().catch(() => ({})) as { error?: string; hint?: string };
				if (!silent) toast.error(err.error || "Could not load workers", err.hint ? { description: err.hint } : {});
				workers = [];
				return;
			}
			workers = (await res.json()) as Worker[];
		} catch (e) {
			console.error(e);
			if (!silent) toast.error("Could not load workers");
			workers = [];
		} finally {
			loading = false;
		}
	}

	async function registerWorker(name: string) {
		registering = true;
		newWorker = null;
		try {
			const res = await fetch(apiUrl("/api/workers/register"), {
				method: "POST",
				headers: { "Content-Type": "application/json" },
				body: JSON.stringify({ name: name || "Unnamed worker" }),
			});
			if (!res.ok) {
				const err = await res.json().catch(() => ({})) as { error?: string; hint?: string };
				toast.error(err.error || "Failed to register", err.hint ? { description: err.hint } : {});
				registering = false;
				return;
			}
			const data = (await res.json()) as Worker;
			newWorker = data;
			showToken = true;
			toast.success("Worker registered", {
				description: "Copy the token and run the agent on your machine.",
			});
			await fetchWorkers();
		} catch (e) {
			toast.error(e instanceof Error ? e.message : "Could not register worker");
		} finally {
			registering = false;
		}
	}

	async function copyToken(token: string) {
		try {
			await navigator.clipboard.writeText(token);
			toast.success("Token copied to clipboard");
		} catch {
			toast.error("Could not copy");
		}
	}

	function oneLiner(token: string): string {
		const base = apiOrigin || "https://your-app.onrender.com";
		return `curl -sSL "${base}/api/worker-agent" -o run-agent.js && KKYBE_API_BASE_URL="${base}" KKYBE_WORKER_TOKEN="${token}" node run-agent.js`;
	}

	async function copyOneLiner(token: string) {
		try {
			await navigator.clipboard.writeText(oneLiner(token));
			toast.success("One-liner copied — paste in your terminal on the worker machine.");
		} catch {
			toast.error("Could not copy");
		}
	}

	function onWorkerFilterChange() {
		previousTopLogId = null;
		void fetchWorkerLogs();
	}

	async function fetchWorkerLogs(silent = false) {
		if (logsLoading) return;
		logsLoading = true;
		try {
			const q = selectedWorkerId ? `?worker_id=${selectedWorkerId}&limit=200` : "?limit=200";
			const res = await fetch(apiUrl(`/api/worker-logs${q}`));
			if (res.ok) {
				const nextLogs = (await res.json()) as WorkerLog[];
				const topId = nextLogs[0]?.id ?? null;
				let newCount = 0;
				if (previousTopLogId != null && topId != null && topId !== previousTopLogId) {
					const prevIndex = nextLogs.findIndex((entry) => entry.id === previousTopLogId);
					newCount = prevIndex === -1 ? nextLogs.length : prevIndex;
				}
				workerLogs = nextLogs;
				previousTopLogId = topId;
				if (newCount > 0) {
					showIncomingLogs(newCount);
					await jumpToNewest();
				}
				lastLogsRefreshAt = new Date().toLocaleTimeString();
			} else {
				workerLogs = [];
				if (!silent) toast.error("Could not load worker logs");
			}
		} catch {
			workerLogs = [];
			if (!silent) toast.error("Could not load worker logs");
		} finally {
			logsLoading = false;
		}
	}

	function formatDate(iso: string | null) {
		if (!iso) return "—";
		try {
			return new Date(iso).toLocaleString();
		} catch {
			return iso;
		}
	}

	function heartbeatAgo(iso: string | null) {
		if (!iso) return "Never";
		try {
			const ms = Date.now() - new Date(iso).getTime();
			if (ms < 60_000) return "Just now";
			if (ms < 3600_000) return `${Math.floor(ms / 60_000)}m ago`;
			return `${Math.floor(ms / 3600_000)}h ago`;
		} catch {
			return "—";
		}
	}

	function logLevelVariant(level: string): "default" | "secondary" | "destructive" | "outline" {
		if (level === "error") return "destructive";
		if (level === "warn") return "secondary";
		return "outline";
	}

	function isLifecycleMessage(message: string): boolean {
		return /picked up job|job #\d+ started|job #\d+ benchmark progress|posting metrics|completed|failed/i.test(message);
	}

	function logRowClass(entry: WorkerLog): string {
		if (entry.level === "error") return "bg-destructive/10";
		if (isLifecycleMessage(entry.message)) return "bg-primary/10";
		if (entry.level === "warn") return "bg-amber-500/10";
		return "";
	}

	onMount(() => {
		if (typeof window !== "undefined") apiOrigin = window.location.origin;
		fetchWorkers();
		fetchWorkerLogs();
		workersRefreshTimer = setInterval(() => {
			void fetchWorkers(true);
		}, WORKERS_REFRESH_MS);
		logsRefreshTimer = setInterval(() => {
			void fetchWorkerLogs(true);
		}, LOG_REFRESH_MS);
	});

	onDestroy(() => {
		if (workersRefreshTimer) clearInterval(workersRefreshTimer);
		if (logsRefreshTimer) clearInterval(logsRefreshTimer);
		if (incomingPulseTimer) clearTimeout(incomingPulseTimer);
	});
</script>

<main class="mx-auto w-full max-w-6xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
	<header class="animate-fade-up">
		<h2 class="font-display text-[28px] font-bold tracking-tight text-white">Workers</h2>
		<p class="mt-1 text-[15px] text-muted-foreground">
			Connect a VM, cluster, or laptop where the Kafka test harness runs. Register a worker to get a token, then run the agent so it polls for experiments and reports metrics.
		</p>
	</header>

	<section class="animate-fade-up delay-2">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Register a worker</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Create a new worker to get a token. Use this token on your machine when running the agent script.
				</Card.Description>
			</Card.Header>
			<Card.Content class="flex flex-wrap items-end gap-4">
				<div class="flex flex-col gap-2">
					<label for="worker-name" class="text-[12px] font-medium text-muted-foreground">Name (optional)</label>
					<input
						id="worker-name"
						type="text"
						bind:value={workerName}
						placeholder="e.g. kafka-vm-1"
						class="h-9 w-64 rounded-md border border-input bg-background px-3 py-1 text-sm text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
					/>
				</div>
				<Button
					onclick={() => registerWorker(workerName.trim())}
					disabled={registering}
				>
					{#if registering}
						<span class="mr-1.5 inline-block h-3 w-3 animate-spin rounded-full border-2 border-primary-foreground/30 border-t-primary-foreground"></span>
					{/if}
					Register worker
				</Button>
			</Card.Content>
			{#if newWorker && showToken}
				<Card.Content class="border-t border-border pt-4 space-y-4">
					<div>
						<p class="mb-2 text-[12px] font-medium text-muted-foreground">Run on your machine (paste in terminal)</p>
						<div class="flex flex-wrap items-center gap-2">
							<code class="block flex-1 min-w-0 rounded bg-muted px-2 py-1.5 font-mono text-[12px] break-all">{oneLiner(newWorker.token)}</code>
							<Button variant="outline" size="sm" onclick={() => copyOneLiner(newWorker!.token)}>Copy one-liner</Button>
						</div>
						<p class="mt-2 text-[12px] text-muted-foreground">
							This downloads the agent from this site and runs it with your token. No need to set env vars manually.
						</p>
					</div>
					<div>
						<p class="mb-1 text-[12px] font-medium text-muted-foreground">Token (store securely; for reference)</p>
						<div class="flex flex-wrap items-center gap-2">
							<code class="rounded bg-muted px-2 py-1.5 font-mono text-[13px] break-all">{newWorker.token}</code>
							<Button variant="ghost" size="sm" onclick={() => copyToken(newWorker!.token)}>Copy token</Button>
						</div>
					</div>
				</Card.Content>
			{/if}
		</Card.Root>
	</section>

	<section class="animate-fade-up delay-3">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Connected workers</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Workers that have registered. When the agent runs, it sends heartbeats; status reflects the last heartbeat.
				</Card.Description>
			</Card.Header>
			<Card.Content>
				{#if loading}
					<p class="py-6 text-center text-muted-foreground">Loading…</p>
				{:else if workers.length === 0}
					<p class="py-6 text-center text-muted-foreground">No workers yet. Register one above.</p>
				{:else}
					<div class="overflow-x-auto">
						<table class="w-full text-left text-sm">
							<thead>
								<tr class="border-b border-border text-muted-foreground">
									<th class="pb-2 pr-4 font-medium">ID</th>
									<th class="pb-2 pr-4 font-medium">Name</th>
									<th class="pb-2 pr-4 font-medium">Status</th>
									<th class="pb-2 pr-4 font-medium">Last heartbeat</th>
									<th class="pb-2 pr-4 font-medium">Created</th>
								</tr>
							</thead>
							<tbody>
								{#each workers as w (w.id)}
									<tr class="border-b border-border/60">
										<td class="py-3 pr-4 font-mono text-[13px]">{w.id}</td>
										<td class="py-3 pr-4">{w.name || "—"}</td>
										<td class="py-3 pr-4">
											{#if w.status === "online"}
												<Badge variant="default">Online</Badge>
											{:else}
												<Badge variant="secondary">Offline</Badge>
											{/if}
										</td>
										<td class="py-3 pr-4 text-muted-foreground">{heartbeatAgo(w.last_heartbeat_at)}</td>
										<td class="py-3 pr-4 text-muted-foreground">{formatDate(w.created_at)}</td>
									</tr>
								{/each}
							</tbody>
						</table>
					</div>
				{/if}
			</Card.Content>
		</Card.Root>
	</section>

	<section class="animate-fade-up delay-4">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Worker logs</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Live logs from registered workers (when the agent is running). Filter by worker or show all.
				</Card.Description>
			</Card.Header>
			<Card.Content class="space-y-3">
				<div class="flex flex-wrap items-center justify-between gap-2">
					<div class="text-[12px] text-muted-foreground">
						Auto-refresh every {LOG_REFRESH_MS / 1000}s{lastLogsRefreshAt ? ` · Last update ${lastLogsRefreshAt}` : ""}
					</div>
					<div class="flex items-center gap-2">
						<span class="inline-flex items-center gap-1 text-[11px] font-medium uppercase tracking-wider text-primary">
							<span class="h-2 w-2 rounded-full bg-primary {incomingPulse ? 'animate-node-active' : ''}"></span>
							Live tail
						</span>
						{#if incomingLogsCount > 0}
							<Badge variant="default">{incomingLogsCount} new log{incomingLogsCount !== 1 ? "s" : ""}</Badge>
						{/if}
					</div>
				</div>
				<div class="flex flex-wrap items-center gap-2">
					<select
						bind:value={selectedWorkerId}
						onchange={onWorkerFilterChange}
						class="h-9 rounded-md border border-input bg-background px-3 py-1 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
					>
						<option value="">All workers</option>
						{#each workers as w (w.id)}
							<option value={w.id}>{w.name || `Worker ${w.id}`}</option>
						{/each}
					</select>
					<Button variant="outline" size="sm" onclick={() => fetchWorkerLogs()} disabled={logsLoading}>
						{#if logsLoading}
							<span class="mr-1.5 inline-block h-3 w-3 animate-spin rounded-full border-2 border-current border-t-transparent"></span>
						{/if}
						Refresh logs
					</Button>
					<Button variant="outline" size="sm" onclick={() => jumpToNewest()}>
						Jump to newest
					</Button>
				</div>
				{#if logsLoading && workerLogs.length === 0}
					<p class="py-4 text-center text-muted-foreground text-sm">Loading logs…</p>
				{:else if workerLogs.length === 0}
					<p class="py-4 text-center text-muted-foreground text-sm">No worker logs yet. Run the agent on a registered worker to see logs here.</p>
				{:else}
					<div bind:this={logsContainerEl} class="max-h-[320px] overflow-y-auto rounded-md border border-border bg-muted/30 font-mono text-[12px]">
						{#each workerLogs as entry (entry.id)}
							<div class="space-y-1 border-b border-border/50 px-3 py-2 last:border-b-0 {logRowClass(entry)}">
								<div class="flex flex-wrap items-center gap-2">
									<span class="shrink-0 text-muted-foreground">{new Date(entry.created_at).toLocaleTimeString()}</span>
									{#if workers.length > 1}
										<span class="shrink-0 text-muted-foreground">W{entry.worker_id}</span>
									{/if}
									<Badge variant={logLevelVariant(entry.level)}>{entry.level}</Badge>
									{#if isLifecycleMessage(entry.message)}
										<Badge variant="default">job event</Badge>
									{/if}
								</div>
								<p class="min-w-0 break-words text-foreground">{entry.message}</p>
								{#if entry.meta && Object.keys(entry.meta).length > 0}
									<pre class="overflow-x-auto rounded-md border border-border bg-background px-2 py-1 text-[11px] text-muted-foreground">{JSON.stringify(entry.meta, null, 2)}</pre>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			</Card.Content>
		</Card.Root>
	</section>

	<section class="animate-fade-up delay-5">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">How to connect a machine</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Register a worker above, then copy the one-liner and paste it in a terminal on your VM or laptop. The agent will download itself from this site and run with your token. <a href="/experiments" class="font-medium text-primary underline decoration-primary/50 hover:decoration-primary">Queue experiments</a> from the Experiments page; the agent will pick them up and metrics will update when runs complete.
				</Card.Description>
			</Card.Header>
		</Card.Root>
	</section>
</main>
