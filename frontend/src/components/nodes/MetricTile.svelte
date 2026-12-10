<!--
  @component
  Tuile d'une grandeur : valeur (ou libellé pour un état), tendance, alerte, mini-courbe 24 h.
  Props : measure (élément de /api/devices : key, value, at, trend, alert, spark, meta).
-->
<script>
  import { ArrowDownRight, ArrowRight, ArrowUpRight, TriangleAlert } from '@lucide/svelte';
  import { formatMeasure, formatNumber, formatState } from '../../lib/format.js';
  import Sparkline from '../ui/Sparkline.svelte';
  import MetricIcon from './MetricIcon.svelte';

  let { measure } = $props();

  const TRENDS = {
    up: { icon: ArrowUpRight, text: 'en hausse' },
    down: { icon: ArrowDownRight, text: 'en baisse' },
    flat: { icon: ArrowRight, text: 'stable' },
  };

  let meta = $derived(measure.meta);
  let isState = $derived(meta.kind === 'state');
  let trend = $derived(TRENDS[measure.trend] ?? TRENDS.flat);
  let alertText = $derived(describeAlert(measure.value, meta));

  /** Phrase expliquant quel seuil est dépassé. */
  function describeAlert(value, metric) {
    if (metric.kind === 'state') return 'État à surveiller';
    if (metric.alert_above != null && value > metric.alert_above) {
      return `Au-dessus de ${formatMeasure(metric.alert_above, metric)}`;
    }
    if (metric.alert_below != null && value < metric.alert_below) {
      return `En dessous de ${formatMeasure(metric.alert_below, metric)}`;
    }
    return '';
  }
</script>

<div class="flex flex-col gap-2 rounded-xl bg-zinc-50 p-4 dark:bg-zinc-800/50">
  <div
    class="flex items-center justify-between gap-2 text-xs font-medium text-zinc-500 dark:text-zinc-400"
  >
    <span class="flex items-center gap-1.5">
      <span style:color={meta.color}><MetricIcon name={meta.icon} size={15} /></span>
      {meta.label}
    </span>
    {#if !isState}
      <span title={trend.text}>
        <trend.icon size={14} aria-hidden="true" />
        <span class="sr-only">Tendance : {trend.text}</span>
      </span>
    {/if}
  </div>

  <!-- Le bloc {#key} rejoue l'animation de mise en valeur à chaque nouvelle valeur. -->
  {#key measure.at}
    <p
      class="value-flash tabular text-3xl font-semibold tracking-tight"
      class:text-rose-600={isState && measure.alert}
    >
      {#if isState}
        {formatState(measure.value, meta)}
      {:else}
        {formatNumber(measure.value, meta.decimals)}<span class="unit">{meta.unit}</span>
      {/if}
    </p>
  {/key}

  {#if measure.alert}
    <p class="flex items-center gap-1 text-xs font-medium text-rose-600 dark:text-rose-400">
      <TriangleAlert size={13} aria-hidden="true" />
      {alertText}
    </p>
  {/if}

  <div style:color={meta.color}>
    <Sparkline points={measure.spark} />
  </div>
</div>

<style>
  .unit {
    margin-left: 0.25rem;
    font-size: 1rem;
    font-weight: 400;
    color: var(--color-zinc-400);
  }
</style>
