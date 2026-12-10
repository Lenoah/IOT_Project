<!--
  @component
  Choix de la période : 1 h, 24 h, 7 j ou personnalisée.
  Props : bind:range ({ period: '24h' } ou { period: 'custom', start, end }).
-->
<script>
  import Segmented from './Segmented.svelte';

  let { range = $bindable() } = $props();

  const OPTIONS = [
    { value: '1h', label: '1 h' },
    { value: '24h', label: '24 h' },
    { value: '7d', label: '7 j' },
    { value: 'custom', label: 'Personnalisée' },
  ];
  const TWO_DAYS_MS = 2 * 24 * 3600 * 1000;

  /** Format de <input type="datetime-local"> : heure locale, sans fuseau. */
  function toInputValue(date) {
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
    return local.toISOString().slice(0, 16);
  }

  let period = $state(range?.period ?? '24h');
  let startInput = $state(toInputValue(new Date(Date.now() - TWO_DAYS_MS)));
  let endInput = $state(toInputValue(new Date()));

  // Une période personnalisée incomplète ou inversée n'est pas transmise.
  $effect(() => {
    if (period !== 'custom') {
      range = { period };
      return;
    }
    const start = new Date(startInput);
    const end = new Date(endInput);
    if (!Number.isNaN(start.getTime()) && !Number.isNaN(end.getTime()) && end > start) {
      range = { period, start: start.toISOString(), end: end.toISOString() };
    }
  });
</script>

<div class="flex flex-wrap items-center gap-2">
  <Segmented options={OPTIONS} bind:value={period} label="Période" />

  {#if period === 'custom'}
    <label class="date-field">
      Du
      <input type="datetime-local" bind:value={startInput} />
    </label>
    <label class="date-field">
      au
      <input type="datetime-local" bind:value={endInput} />
    </label>
  {/if}
</div>

<style>
  .date-field {
    display: flex;
    align-items: center;
    gap: 0.25rem;
    font-size: 0.75rem;
    color: var(--color-zinc-500);
  }
  .date-field input {
    border: 1px solid var(--color-zinc-200);
    border-radius: 0.5rem;
    background: white;
    padding: 0.25rem 0.5rem;
    color: var(--color-zinc-900);
  }
  :global(.dark) .date-field input {
    border-color: var(--color-zinc-700);
    background: var(--color-zinc-900);
    color: var(--color-zinc-100);
  }
</style>
