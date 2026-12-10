<!--
  @component
  Graphique ECharts, redessiné quand l'option, le thème ou la largeur changent.
  Props : option, height, label (pour les lecteurs d'écran).
-->
<script>
  import { onDestroy } from 'svelte';
  import { echarts } from '../../lib/charts/echarts.js';
  import { ui } from '../../lib/ui.svelte.js';

  let { option, height = 280, label = 'Graphique' } = $props();

  let container = $state();
  let chart = null;
  let resizeObserver = null;

  /** Création au premier affichage, puis suivi de la taille. */
  function ensureChart() {
    if (chart) return;
    chart = echarts.init(container, null, { renderer: 'svg' });
    resizeObserver = new ResizeObserver(() => chart?.resize());
    resizeObserver.observe(container);
  }

  $effect(() => {
    // Lire ui.dark redessine le graphique à chaque changement de thème.
    ui.dark;
    if (!container || !option) return;
    ensureChart();
    chart.setOption(option, true);
  });

  onDestroy(() => {
    resizeObserver?.disconnect();
    chart?.dispose();
  });
</script>

<div
  bind:this={container}
  role="img"
  aria-label={label}
  class="w-full"
  style:height="{height}px"
></div>
