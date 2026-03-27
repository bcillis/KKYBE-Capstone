<script lang="ts">
	import * as Card from "$lib/components/ui/card";
	import { Button } from "$lib/components/ui/button";
</script>

<main class="mx-auto w-full max-w-6xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
	<header class="animate-fade-up space-y-2">
		<h2 class="font-display text-[28px] font-bold tracking-tight text-white">Control Panel</h2>
		<p class="text-[15px] text-muted-foreground">
			Run experiments, manage the queue, connect workers, and view metrics.
		</p>
	</header>

	<section class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 animate-fade-up delay-2">
		<a href="/experiments" class="block transition-opacity hover:opacity-90">
			<Card.Root class="h-full border-border bg-card transition-colors hover:border-primary/50">
				<Card.Header>
					<div class="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/15 text-primary">
						<svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
							<path stroke-linecap="round" stroke-linejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
						</svg>
					</div>
					<Card.Title class="font-display text-[15px] text-white">Experiments</Card.Title>
					<Card.Description class="text-[13px] text-muted-foreground">
						Select plugin (baseline or durable metadata), schedule runs, and manage the experiment queue.
					</Card.Description>
				</Card.Header>
			</Card.Root>
		</a>

		<a href="/workers" class="block transition-opacity hover:opacity-90">
			<Card.Root class="h-full border-border bg-card transition-colors hover:border-primary/50">
				<Card.Header>
					<div class="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/15 text-primary">
						<svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
							<path stroke-linecap="round" stroke-linejoin="round" d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01" />
						</svg>
					</div>
					<Card.Title class="font-display text-[15px] text-white">Workers</Card.Title>
					<Card.Description class="text-[13px] text-muted-foreground">
						Connect a Kafka cluster, VM, or laptop. Register a worker and run the agent to execute experiments.
					</Card.Description>
				</Card.Header>
			</Card.Root>
		</a>

		<a href="/metrics" class="block transition-opacity hover:opacity-90">
			<Card.Root class="h-full border-border bg-card transition-colors hover:border-primary/50">
				<Card.Header>
					<div class="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/15 text-primary">
						<svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
							<path stroke-linecap="round" stroke-linejoin="round" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
						</svg>
					</div>
					<Card.Title class="font-display text-[15px] text-white">Metrics</Card.Title>
					<Card.Description class="text-[13px] text-muted-foreground">
						View aggregated metrics from experiment runs: request reduction, latency, recovery time.
					</Card.Description>
				</Card.Header>
			</Card.Root>
		</a>
	</section>

	<section class="animate-fade-up delay-3">
		<Card.Root class="border-border bg-card">
			<Card.Header>
				<Card.Title class="font-display text-[15px] text-white">Quick start</Card.Title>
				<Card.Description class="text-[13px] text-muted-foreground">
					Register a worker on the machine where your Kafka test harness runs, then queue experiments from the Experiments page. When the worker polls the queue, it runs the harness with the selected plugin and posts metrics back so the dashboard updates.
				</Card.Description>
			</Card.Header>
			<Card.Content class="flex flex-wrap gap-3">
				<Button variant="default" href="/workers">Connect a worker</Button>
				<Button variant="outline" href="/experiments">Queue an experiment</Button>
				<Button variant="outline" href="/metrics">View metrics</Button>
			</Card.Content>
		</Card.Root>
	</section>
</main>
