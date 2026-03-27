<script lang="ts">
	import favicon from '$lib/assets/favicon.svg';
	import { Toaster } from '$lib/components/ui/sonner';
	import { page } from '$app/stores';
	import '../app.css';
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
	<title>Kafka Tiered Storage Lab</title>
	<meta name="theme-color" content="#1a1a1f" />
</svelte:head>

<div class="dark min-h-screen bg-gradient-to-b from-background via-background to-muted/20">
	<header class="sticky top-0 z-40">
		<div class="mx-auto w-full max-w-6xl px-4 py-3 sm:px-6">
			<div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-card/90 px-4 py-3 shadow-sm backdrop-blur sm:px-6">
				<a href="/" class="flex items-center gap-2.5">
					<div class="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-primary">
						<span class="font-display text-[11px] font-bold text-primary-foreground">K</span>
					</div>
					<span class="font-display text-[15px] font-semibold tracking-tight text-foreground">Kafka Tiered Storage Lab</span>
				</a>

				<nav class="flex flex-wrap items-center justify-end gap-2">
					<a
						href="/"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						Control Panel
					</a>
					<a
						href="/experiments"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/experiments' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						Experiments
					</a>
					<a
						href="/workers"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/workers' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						Workers
					</a>
					<a
						href="/metrics"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/metrics' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						Metrics
					</a>
					<a
						href="/project"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/project' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						About
					</a>
					<a
						href="/qr"
						class="rounded-md px-3 py-2 text-[13px] font-medium transition-colors {$page.url.pathname === '/qr' ? 'bg-accent text-accent-foreground' : 'text-muted-foreground hover:text-accent-foreground hover:bg-accent'}"
					>
						QR
					</a>
				</nav>
			</div>
		</div>
	</header>
	<slot />
	<Toaster />
</div>
