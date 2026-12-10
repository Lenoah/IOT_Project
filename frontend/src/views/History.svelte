<!--
  @component
  Vue Historique : courbe d'une grandeur par nœud, statistiques, export.
-->
<script>
  import { onMount } from 'svelte';
  import { ChartLine, Download } from '@lucide/svelte';
  import { api, exportUrl } from '../lib/api.js';
  import { historyChartOption } from '../lib/charts/options.js';
  import { deviceColor, deviceDashArray, registerDevices } from '../lib/colors.js';
  import { formatMeasure, formatPercent } from '../lib/format.js';
  import { onLive } from '../lib/live.svelte.js';
  import MetricIcon from '../components/nodes/MetricIcon.svelte';
  import Chart from '../components/ui/Chart.svelte';
  import EmptyState from '../components/ui/EmptyState.svelte';
  import RangePicker from '../components/ui/RangePicker.svelte';
  import Section from '../components/ui/Section.svelte';
  import Skeleton from '../components/ui/Skeleton.svelte';

  let metrics = $state(null); // grandeurs disponibles
  let metricKey = $state(null); // grandeur affichée
  let range = $state({ period: '24h' });
  let hiddenDevices = $state([]); // nœuds décochés par l'utilisateur
  let series = $state(null); // réponse de /api/series
  let loading = $state(false);
  let error = $state('');

  let metric = $derived(metrics?.find((m) => m.key === metricKey));
  let availableDevices = $derived(metric?.devices ?? []);
  let shownDevices = $derived(availableDevices.filter((id) => !hiddenDevices.includes(id)));
  let statCards = $derived(series?.stats ? describeStats(series.stats, series.metric) : []);

  /** Chiffres sous la courbe ; pour un état 0/1, la part « vraie » remplace min et max. */
  function describeStats(stats, meta) {
    const count = { label: 'Mesures', value: stats.count.toLocaleString('fr-FR') };
    if (meta.kind === 'state') {
      const whenTrue = meta.states?.[1] ?? 'Oui';
      const trueCount = Math.round(stats.avg * stats.count);
      return [
        { label: `Part « ${whenTrue} »`, value: formatPercent(stats.avg, 0) },
        { label: `Mesures « ${whenTrue} »`, value: trueCount.toLocaleString('fr-FR') },
        count,
      ];
    }
    return [
      { label: 'Minimum', value: formatMeasure(stats.min, meta) },
      { label: 'Moyenne', value: formatMeasure(stats.avg, meta) },
      { label: 'Maximum', value: formatMeasure(stats.max, meta) },
      count,
    ];
  }

  // ── Chargement des données ──

  async function loadMetrics() {
    try {
      metrics = (await api.metrics()).metrics;
      registerDevices(metrics.flatMap((m) => m.devices));
      // Température par défaut, sinon la première grandeur.
      metricKey = metrics.find((m) => m.key === 'temperature')?.key ?? metrics[0]?.key ?? null;
    } catch (e) {
      error = e.message;
    }
  }

  // Une réponse arrivée après une requête plus récente est ignorée.
  let latestRequest = 0;

  async function loadSeries() {
    if (!metricKey || shownDevices.length === 0) {
      series = null;
      return;
    }
    const requestId = ++latestRequest;
    loading = true;
    try {
      const response = await api.series(metricKey, range, shownDevices);
      if (requestId === latestRequest) {
        series = response;
        error = '';
      }
    } catch (e) {
      if (requestId === latestRequest) error = e.message;
    } finally {
      if (requestId === latestRequest) loading = false;
    }
  }

  // Recharge quand la grandeur, la période ou les nœuds changent.
  $effect(() => {
    metricKey;
    range;
    shownDevices.length;
    loadSeries();
  });

  onMount(() => {
    loadMetrics();
    // Nouveau message contenant la grandeur affichée : courbe mise à jour.
    return onLive((event) => {
      const isRelevant = metricKey in (event.measures ?? {});
      if (isRelevant && range.period !== 'custom') loadSeries();
    });
  });

  // ── Actions de l'utilisateur ──

  function selectMetric(key) {
    metricKey = key;
    hiddenDevices = [];
  }

  function toggleDevice(deviceId) {
    hiddenDevices = hiddenDevices.includes(deviceId)
      ? hiddenDevices.filter((id) => id !== deviceId)
      : [...hiddenDevices, deviceId];
  }

  function deviceName(deviceId) {
    return series?.series.find((serie) => serie.device_id === deviceId)?.name ?? deviceId;
  }
</script>

<header class="page-header with-actions">
  <div>
    <h1>Historique</h1>
    <p>Évolution d'une grandeur dans le temps, nœud par nœud.</p>
  </div>
  <RangePicker bind:range />
</header>

{#if error && !metrics}
  <EmptyState icon={ChartLine} title="Impossible de charger les grandeurs" text={error} />
{:else if !metrics}
  <Skeleton class="h-96" />
{:else if metrics.length === 0}
  <EmptyState
    icon={ChartLine}
    title="Aucune grandeur mesurée pour l'instant"
    text="Les courbes apparaîtront dès qu'un nœud enverra un message décodé par TTN."
  />
{:else}
  <!-- Choix de la grandeur : la liste est découverte dans les messages reçus. -->
  <div class="mb-4 flex flex-wrap gap-2" role="radiogroup" aria-label="Grandeur">
    {#each metrics as m (m.key)}
      <button
        type="button"
        role="radio"
        aria-checked={metricKey === m.key}
        class="metric-chip"
        class:selected={metricKey === m.key}
        onclick={() => selectMetric(m.key)}
      >
        <MetricIcon name={m.icon} size={15} />
        {m.label}{m.unit ? ` (${m.unit})` : ''}
      </button>
    {/each}
  </div>

  <Section
    title={metric ? `${metric.label}${metric.unit ? ` en ${metric.unit}` : ''}` : ''}
    subtitle="Molette ou pincement pour zoomer ; survol pour lire une valeur."
  >
    {#snippet actions()}
      <!-- Cases à cocher des nœuds : elles servent aussi de légende (couleur et style de trait). -->
      {#each availableDevices as deviceId (deviceId)}
        <label class="device-toggle">
          <input
            type="checkbox"
            class="accent-accent-600"
            checked={!hiddenDevices.includes(deviceId)}
            onchange={() => toggleDevice(deviceId)}
          />
          <svg width="18" height="6" aria-hidden="true">
            <line
              x1="1"
              y1="3"
              x2="17"
              y2="3"
              stroke={deviceColor(deviceId)}
              stroke-width="2"
              stroke-dasharray={deviceDashArray(deviceId)}
              stroke-linecap="round"
            />
          </svg>
          {deviceName(deviceId)}
        </label>
      {/each}
    {/snippet}

    {#if loading && !series}
      <Skeleton class="h-80" />
    {:else if !series?.series?.length}
      <EmptyState
        icon={ChartLine}
        title="Pas de donnée sur cette période"
        text="Essayez une période plus longue ou un autre nœud."
      />
    {:else}
      <Chart option={historyChartOption(series)} height={360} label="Courbe {metric?.label}" />

      {#if statCards.length}
        <dl class="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          {#each statCards as card (card.label)}
            <div class="stat">
              <dt>{card.label}</dt>
              <dd>{card.value}</dd>
            </div>
          {/each}
        </dl>
      {/if}
    {/if}

    <div class="export-bar">
      <span>Exporter les messages de cette période :</span>
      <a href={exportUrl('csv', range, shownDevices)} download class="export-link">
        <Download size={13} aria-hidden="true" /> CSV
      </a>
      <a href={exportUrl('json', range, shownDevices)} download class="export-link">
        <Download size={13} aria-hidden="true" /> JSON
      </a>
    </div>
  </Section>
{/if}

<style>
  .metric-chip {
    display: flex;
    align-items: center;
    gap: 0.375rem;
    border: 1px solid var(--color-zinc-200);
    border-radius: 9999px;
    background: white;
    padding: 0.375rem 0.875rem;
    font-size: 0.875rem;
    color: var(--color-zinc-700);
  }
  .metric-chip.selected {
    border-color: var(--color-accent-600);
    background: var(--color-accent-600);
    color: white;
  }
  :global(.dark) .metric-chip:not(.selected) {
    border-color: var(--color-zinc-700);
    background: var(--color-zinc-900);
    color: var(--color-zinc-300);
  }
  .device-toggle {
    display: flex;
    cursor: pointer;
    align-items: center;
    gap: 0.375rem;
    border: 1px solid var(--color-zinc-200);
    border-radius: 0.5rem;
    padding: 0.25rem 0.625rem;
    font-size: 0.75rem;
  }
  :global(.dark) .device-toggle {
    border-color: var(--color-zinc-700);
  }
  .stat {
    border-radius: 0.75rem;
    background: var(--color-zinc-50);
    padding: 0.75rem 1rem;
  }
  :global(.dark) .stat {
    background: rgb(39 39 42 / 0.5);
  }
  .stat dt {
    font-size: 0.75rem;
    color: var(--color-zinc-500);
  }
  .stat dd {
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
  .export-bar {
    margin-top: 1.25rem;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.5rem;
    border-top: 1px solid var(--color-zinc-100);
    padding-top: 1rem;
    font-size: 0.75rem;
    color: var(--color-zinc-500);
  }
  :global(.dark) .export-bar {
    border-color: var(--color-zinc-800);
  }
  .export-link {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    border: 1px solid var(--color-zinc-200);
    border-radius: 0.5rem;
    padding: 0.25rem 0.625rem;
    font-weight: 500;
    color: var(--color-zinc-700);
  }
  .export-link:hover {
    background: var(--color-zinc-50);
  }
  :global(.dark) .export-link {
    border-color: var(--color-zinc-700);
    color: var(--color-zinc-200);
  }
</style>
