<script lang="ts">
	import * as Tabs from "$lib/components/ui/tabs";
	import * as Card from "$lib/components/ui/card";
	import * as Accordion from "$lib/components/ui/accordion";
	import { Badge } from "$lib/components/ui/badge";
	import { Separator } from "$lib/components/ui/separator";

	let tabValue = "overview";
</script>

<div class="w-full min-h-screen">
	<main class="mx-auto w-full max-w-4xl space-y-6 p-4 py-8 sm:p-6 sm:py-10">
		<header class="animate-fade-up space-y-2">
			<p class="font-display text-[13px] font-medium uppercase tracking-wide text-primary">Capstone Project</p>
			<h1 class="font-display text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
				Reducing Cloud Object-Store Cost in Apache Kafka via Different Remote Log Layouts
			</h1>
			<p class="text-[15px] text-muted-foreground">
				Full project overview, methodology, and background. Use the tabs below to explore.
			</p>
		</header>

		<Tabs.Root bind:value={tabValue} class="w-full">
			<Tabs.List class="grid w-full grid-cols-2 gap-1 rounded-lg bg-muted p-1 sm:grid-cols-3 lg:grid-cols-6">
				<Tabs.Trigger value="overview" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Overview</Tabs.Trigger>
				<Tabs.Trigger value="problem" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Problem</Tabs.Trigger>
				<Tabs.Trigger value="metrics" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Metrics</Tabs.Trigger>
				<Tabs.Trigger value="methodology" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Methodology</Tabs.Trigger>
				<Tabs.Trigger value="background" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Background</Tabs.Trigger>
				<Tabs.Trigger value="findings" class="min-h-[44px] rounded-md px-3 py-2.5 text-[13px] font-medium text-muted-foreground transition-colors data-[state=active]:bg-primary data-[state=active]:text-primary-foreground data-[state=active]:shadow-sm sm:min-h-0 sm:py-2">Findings</Tabs.Trigger>
			</Tabs.List>

			<div class="mt-6 space-y-6">
				<!-- Overview -->
				<Tabs.Content value="overview" class="space-y-6 focus:outline-none">
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Project overview</Card.Title>
							<Card.Description class="text-muted-foreground">Kafka, remote storage, and our hypothesis</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-4 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								<strong class="text-foreground">Apache Kafka</strong> is a distributed system for real-time data streaming where data is continuously stored and consumed. To reduce local storage usage, Kafka can use <strong class="text-foreground">remote storage</strong> by moving data from local disks to remote object storage (e.g. cloud S3). The way this data is stored remotely affects <strong class="text-foreground">bandwidth usage</strong>, <strong class="text-foreground">storage operations</strong>, and therefore <strong class="text-foreground">cost</strong>.
							</p>
							<p>
								Existing implementations like the <Badge variant="secondary" class="border-border bg-muted text-muted-foreground">Aiven plugin</Badge> rely on <strong class="text-foreground">segment-based</strong> remote storage: whole log segments are stored as objects. This can increase bandwidth usage during <strong class="text-foreground">recovery</strong> and <strong class="text-foreground">cold reads</strong> when only small portions of data are needed.
							</p>
							<div class="rounded-lg border border-primary/30 bg-primary/10 p-4">
								<p class="font-semibold text-primary">Our hypothesis</p>
								<p class="mt-1 text-muted-foreground">
									A <strong class="text-foreground">manifest-first, chunked</strong> layout can lower object-store bandwidth and request costs without violating latency and recovery constraints.
								</p>
							</div>
						</Card.Content>
					</Card.Root>
				</Tabs.Content>

				<!-- Problem -->
				<Tabs.Content value="problem" class="space-y-6 focus:outline-none">
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Problem statement</Card.Title>
							<Card.Description class="text-muted-foreground">Why segment-based remote storage can be costly</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-4 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								Kafka tiered storage systems commonly store <strong>complete log segments</strong> in remote object storage. During <strong>broker recovery</strong> and <strong>cold-read workloads</strong>, this design can require transferring large amounts of data even when only small portions are needed.
							</p>
							<p>
								Object storage cost depends on both <strong>data transferred</strong> and the <strong>number of storage operations</strong>. So this can lead to inefficient resource usage. The extent to which alternative remote data layouts can reduce this overhead while maintaining acceptable latency and recovery performance has not been empirically evaluated or explored.
							</p>
						</Card.Content>
					</Card.Root>
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Objectives</Card.Title>
						</Card.Header>
						<Card.Content class="space-y-2 text-[13px] text-muted-foreground">
							<ul class="list-inside list-disc space-y-1">
								<li>Reduce overall storage cost in Apache Kafka systems by optimizing remote storage data layout.</li>
								<li>Ensure any cost optimization does not significantly degrade cold-read latency or recovery performance.</li>
							</ul>
						</Card.Content>
					</Card.Root>
				</Tabs.Content>

				<!-- Metrics & cost -->
				<Tabs.Content value="metrics" class="space-y-6 focus:outline-none">
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Metrics & cost model</Card.Title>
							<Card.Description class="text-muted-foreground">What we measure and how cost is modeled</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-4 text-[13px] text-muted-foreground leading-relaxed">
							<p class="font-medium text-foreground">We focus on:</p>
							<ul class="list-inside list-disc space-y-1">
								<li><strong>Object-store bytes</strong> — main cost driver; bytes downloaded/uploaded to the cloud (higher bytes → higher cost and longer retrieval).</li>
								<li><strong>Object-store request count</strong> — cloud providers charge per API call; we measure GET/retrieval calls since each is billable.</li>
								<li><strong>Cold-read latency</strong> — p50, p95, p99 (see below).</li>
								<li><strong>Recovery time</strong> — time to first cold read after restart.</li>
								<li><strong>Throughput under load</strong> — producer MB/s and consumer MB/s; baseline to ensure our changes don’t add unacceptable overhead.</li>
							</ul>
							<Separator class="my-4" />
							<div class="rounded-lg border border-border bg-muted/50 p-4 font-mono text-[13px]">
								<p class="font-semibold text-primary">Total cost = (bytes transferred × $/GB) + (requests × $/request)</p>
							</div>
							<p>
								<strong>Trade-off:</strong> Reducing API GET calls means retrieving bigger chunks, which lowers cost but can increase time to find the requested data → higher latency. We aim to decrease bytes and requests while keeping latency, recovery, and throughput within acceptable bounds.
							</p>
						</Card.Content>
					</Card.Root>

					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Latency percentiles (p50, p95, p99)</Card.Title>
							<Card.Description class="text-muted-foreground">What “acceptable latency” means</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-4 text-[13px] text-muted-foreground leading-relaxed">
							<ul class="space-y-2">
								<li><Badge variant="outline" class="font-mono">p50</Badge> — Median fetch time; 50% of requests complete in ≤ this duration.</li>
								<li><Badge variant="outline" class="font-mono">p95</Badge> — 95% of requests ≤ this time; the other 5% take longer (occasional slowness).</li>
								<li><Badge variant="outline" class="font-mono">p99</Badge> — Worst-case; 1% of requests take this long. Important for production consistency.</li>
							</ul>
							<div class="rounded-lg border border-primary/30 bg-primary/10 p-4">
								<p class="font-semibold text-primary">Example</p>
								<p class="mt-1 text-muted-foreground">
									Plugin A: p50=10ms, p99=1000ms. Plugin B: p50=20ms, p99=40ms. A feels faster most of the time, but B is much more consistent and reduces worst-case latency—often better for production.
								</p>
							</div>
						</Card.Content>
					</Card.Root>

					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Throughput baseline</Card.Title>
						</Card.Header>
						<Card.Content class="text-[13px] text-muted-foreground">
							<p>
								We aim to stay within <strong>≤5–10%</strong> of baseline throughput. Anything above <strong>20%</strong> degradation would mean our solution adds unacceptable overhead.
							</p>
						</Card.Content>
					</Card.Root>
				</Tabs.Content>

				<!-- Methodology -->
				<Tabs.Content value="methodology" class="space-y-6 focus:outline-none">
					<Accordion.Root type="multiple" class="w-full">
						<Accordion.Item value="harness">
							<Accordion.Trigger class="text-left font-semibold">Test harness</Accordion.Trigger>
							<Accordion.Content class="text-[13px] text-muted-foreground">
								<p class="pb-2">
									All experiments use a unified benchmarking harness for workload generation, metric collection, and result aggregation. The harness deploys Kafka clusters, configures producers and consumers, plugs in the configured plugin (Aiven for baseline or custom plugins per experiment), and records end-to-end metrics: throughput, latency, resource utilization. Metrics are collected via Kafka’s built-in monitoring and system monitors, then stored centrally for post-processing and analysis.
								</p>
							</Accordion.Content>
						</Accordion.Item>
						<Accordion.Item value="workload">
							<Accordion.Trigger class="text-left font-semibold">Workload</Accordion.Trigger>
							<Accordion.Content class="text-[13px] text-muted-foreground">
								<p class="pb-2">
									Workloads simulate realistic streaming with configurable message sizes, producer concurrency, and total data volume. Each workload has sustained producer traffic and continuous consumption to avoid backlog. Message payloads are synthetic but fixed across experiments. Network conditions are controlled by the same deployment environment; chunk size and data volume (message size, count, topic config) are fixed unless explicitly varied.
								</p>
							</Accordion.Content>
						</Accordion.Item>
						<Accordion.Item value="variables">
							<Accordion.Trigger class="text-left font-semibold">Variables</Accordion.Trigger>
							<Accordion.Content class="space-y-3 text-[13px] text-muted-foreground leading-relaxed">
								<p><strong>Independent:</strong> Remote storage implementation (we swap the plugin; everything else stays the same).</p>
								<p><strong>Dependent:</strong> The metrics in our cost model (bytes, requests, latency, recovery, throughput).</p>
								<p><strong>Controlled:</strong> Workload (message size, data volume, chunk size), producer/consumer config, workload generator, Kafka config, input parameters, deployment settings, cloud account.</p>
							</Accordion.Content>
						</Accordion.Item>
						<Accordion.Item value="baseline">
							<Accordion.Trigger class="text-left font-semibold">Baseline: Managed Kafka (Aiven)</Accordion.Trigger>
							<Accordion.Content class="text-[13px] text-muted-foreground">
								<p class="pb-2">
									The baseline uses Kafka deployed via Aiven with default production-recommended configurations. No manual tuning beyond workload-specific parameters. This represents an existing, widely used managed Kafka solution and is the reference for all comparisons.
								</p>
							</Accordion.Content>
						</Accordion.Item>
						<Accordion.Item value="procedure">
							<Accordion.Trigger class="text-left font-semibold">Experimental procedure</Accordion.Trigger>
							<Accordion.Content class="text-[13px] text-muted-foreground">
								<p class="pb-2">
									Each experiment is run multiple times; results are averaged to reduce transient effects. Between runs, clusters are reset to a clean state. Performance improvements are reported relative to the baseline.
								</p>
							</Accordion.Content>
						</Accordion.Item>
					</Accordion.Root>
				</Tabs.Content>

				<!-- Background -->
				<Tabs.Content value="background" class="space-y-6 focus:outline-none">
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Apache Kafka overview</Card.Title>
							<Card.Description class="text-muted-foreground">Log-based streaming and why it’s fast</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-3 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								Apache Kafka is a distributed <strong>log-based</strong> system for real-time data streaming—a publish–subscribe bus that moves large volumes of data between systems. It is designed for <strong>high-throughput</strong> workloads where data is continuously produced, stored, and consumed.
							</p>
							<p>
								Kafka uses an <strong>append-only log</strong>: data is written sequentially to disk and not modified after write. That avoids random disk writes, indexing, and complex queries, so it can sustain very high ingestion and replay rates. Consumers read sequentially and can replay historical data independently.
							</p>
							<p>
								Data is organized into <strong>topics</strong> and <strong>partitions</strong> (ordered logs). Partitions are replicated across brokers; one broker is the <strong>leader</strong>, others hold <strong>replicas</strong>. On broker failure, leadership moves to a replica.
							</p>
						</Card.Content>
					</Card.Root>

					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Tiered storage in Kafka</Card.Title>
							<Card.Description class="text-muted-foreground">KIP-405 and remote object storage</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-3 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								Traditionally Kafka keeps all log data on <strong>local disks</strong>. That gives low latency for recent data but limits retention and increases cost at scale.
							</p>
							<p>
								<strong>Tiered storage</strong> lets older log segments be offloaded to <strong>remote object storage</strong> (e.g. cloud). That reduces local storage while still allowing access to historical data. The architecture is standardized through <Badge variant="secondary">KIP-405</Badge>, which defines interfaces for uploading, indexing, and retrieving remote log segments.
							</p>
						</Card.Content>
					</Card.Root>

					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Existing implementations & cost implications</Card.Title>
						</Card.Header>
						<Card.Content class="space-y-3 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								Implementations like the <strong>Aiven RemoteLogStorage</strong> plugin store <strong>complete log segments and index files</strong> as objects. This segment-based layout matches Kafka’s log structure and simplifies broker integration. But during cold reads and broker recovery, the broker may need to fetch large segment-level metadata or data to serve a small range of records—so it can transfer much more data than necessary.
							</p>
							<p>
								Cloud object storage charges for <strong>data transferred</strong> and <strong>number of operations</strong>. So the remote data layout has a direct impact on cost. <strong>Manifest-based or chunked</strong> designs (decoupling fine-grained metadata from bulk data) have been used in other storage systems; their impact on Kafka tiered storage cost and performance has not been systematically evaluated until work like ours.
							</p>
						</Card.Content>
					</Card.Root>
				</Tabs.Content>

				<!-- Findings -->
				<Tabs.Content value="findings" class="space-y-6 focus:outline-none">
					<Card.Root class="rounded-lg border border-border bg-card transition-colors hover:border-border/80">
						<Card.Header>
							<Card.Title class="font-display text-foreground">Findings</Card.Title>
							<Card.Description class="text-muted-foreground">To be filled after results</Card.Description>
						</Card.Header>
						<Card.Content class="space-y-4 text-[13px] text-muted-foreground leading-relaxed">
							<p>
								This section will include: <strong>Evaluation</strong>, <strong>Results</strong>, <strong>Conclusion</strong>, and <strong>Future work</strong>.
							</p>
							<ul class="list-inside list-disc space-y-1">
								<li>Tables and plots comparing bytes vs requests, latency, and recovery (A vs B).</li>
								<li>When manifest-first helps and the trade-offs (requests vs bytes).</li>
								<li>Why Aiven’s segment-based design still makes sense in some cases.</li>
							</ul>
							<p class="rounded-lg border border-dashed border-border bg-muted/50 p-4 text-muted-foreground italic">
								Results will be added once experiments are complete.
							</p>
						</Card.Content>
					</Card.Root>
				</Tabs.Content>
			</div>
		</Tabs.Root>

		<footer class="pt-4 text-center text-[13px] text-muted-foreground">
			<a href="/" class="underline hover:text-primary">Back to home</a>
			<span class="mx-2">·</span>
			<a href="/#demo" class="underline hover:text-primary">Go to demo</a>
			<span class="mx-2">·</span>
			<a href="/metrics" class="underline hover:text-primary">Metrics dashboard</a>
		</footer>
	</main>
</div>
