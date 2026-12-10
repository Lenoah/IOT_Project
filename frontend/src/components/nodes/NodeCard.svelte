<!--
  @component
  Carte d'un nœud (vue Maintenant) : tuiles des grandeurs, ou octets bruts si rien n'est décodé.
  Props : device (/api/devices).
-->
<script>
  import { relativeTime } from '../../lib/format.js';
  import { clock } from '../../lib/live.svelte.js';
  import InfoTip from '../ui/InfoTip.svelte';
  import StatusPill from '../ui/StatusPill.svelte';
  import MetricTile from './MetricTile.svelte';
  import RadioSummary from './RadioSummary.svelte';
  import UndecodedPayload from './UndecodedPayload.svelte';

  let { device } = $props();

  const PULSE_DURATION_MS = 1300;
  const SILENT_HINT =
    "Un nœud est « silencieux » s'il n'a rien envoyé depuis 3 fois son intervalle " +
    'habituel (5 minutes au minimum).';

  let hasMeasures = $derived(device.measures.length > 0);
  let statusKind = $derived(hasMeasures ? device.status : 'waiting');

  // Pulsation quand la date du dernier message change.
  let pulsing = $state(false);
  let previousLastSeen; // variable simple, volontairement non réactive

  $effect(() => {
    const lastSeen = device.last_seen;
    const isNewMessage = previousLastSeen !== undefined && lastSeen !== previousLastSeen;
    previousLastSeen = lastSeen;
    if (!isNewMessage) return;

    pulsing = true;
    const timer = setTimeout(() => (pulsing = false), PULSE_DURATION_MS);
    return () => clearTimeout(timer);
  });
</script>

<article class="card" class:pulse-once={pulsing}>
  <header class="mb-5 flex flex-wrap items-start justify-between gap-3">
    <div class="min-w-0">
      <h2 class="truncate text-lg font-semibold tracking-tight">{device.name}</h2>
      <p class="font-mono text-xs text-zinc-400">{device.device_id}</p>
    </div>
    <div class="flex flex-wrap items-center gap-2">
      <span class="text-xs text-zinc-500 tabular dark:text-zinc-400" title={device.last_seen}>
        {relativeTime(device.last_seen, clock.now)}
      </span>
      <StatusPill kind={statusKind} />
      {#if statusKind === 'silent'}
        <InfoTip text={SILENT_HINT} align="right" label="Pourquoi silencieux ?" />
      {/if}
    </div>
  </header>

  {#if hasMeasures}
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
      {#each device.measures as measure (measure.key)}
        <MetricTile {measure} />
      {/each}
    </div>
  {:else}
    <UndecodedPayload hex={device.last.payload_hex} text={device.last.payload_text} />
  {/if}

  <footer
    class="mt-5 border-t border-zinc-100 pt-4 text-xs text-zinc-500 dark:border-zinc-800 dark:text-zinc-400"
  >
    <RadioSummary {device} />
  </footer>
</article>

<style>
  .card {
    border-radius: 1rem;
    border: 1px solid rgb(228 228 231 / 0.8);
    background: white;
    padding: 1.5rem;
  }
  :global(.dark) .card {
    border-color: var(--color-zinc-800);
    background: var(--color-zinc-900);
  }
</style>
