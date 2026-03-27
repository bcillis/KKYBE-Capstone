<script lang="ts">
	const targetUrl = "https://kafkabench.onrender.com/";
	const qrSrc = "/kafkabench-qr.svg";
</script>

<main class="mx-auto w-full max-w-4xl space-y-8 px-4 py-8 sm:px-6 sm:py-10">
	<header class="animate-fade-up space-y-2">
		<h2 class="font-display text-[28px] font-bold tracking-tight text-white">QR Access</h2>
		<p class="text-[15px] text-muted-foreground">
			Scan this QR code on a phone or tablet to open the live capstone app.
		</p>
	</header>

	<section class="animate-fade-up delay-2">
		<div class="rounded-xl border border-border bg-card p-4 sm:p-6">
			<div class="mx-auto w-full max-w-[360px] rounded-xl bg-white p-3 sm:p-4">
				<img
					src={qrSrc}
					alt="QR code linking to kafkabench.onrender.com"
					class="mx-auto h-auto w-full rounded-md"
					loading="lazy"
				/>
			</div>
			<p class="mt-4 text-center text-[13px] text-muted-foreground break-all">{targetUrl}</p>
			<div class="mt-4 flex justify-center">
				<a
					href={targetUrl}
					target="_blank"
					rel="noopener noreferrer"
					class="inline-flex min-h-[40px] items-center rounded-md border border-primary/50 bg-primary/15 px-4 py-2 text-[13px] font-medium text-primary hover:bg-primary/25"
				>
					Open Link
				</a>
			</div>
		</div>
	</section>
</main>
