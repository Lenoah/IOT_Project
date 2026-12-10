<!--
  @component
  Mini-courbe SVG des dernières 24 h.
  Props : points ([date, valeur] chronologiques), color.
-->
<script>
  let { points = [], color = 'currentColor' } = $props();

  const WIDTH = 120;
  const HEIGHT = 36;
  const MARGIN = 3;

  /** Chemin SVG, valeurs ramenées entre le bas et le haut du cadre. */
  let path = $derived.by(() => {
    if (points.length < 2) return '';
    const values = points.map((point) => point[1]);
    const min = Math.min(...values);
    const range = Math.max(...values) - min || 1;
    return values
      .map((value, index) => {
        const x = (index / (values.length - 1)) * WIDTH;
        const y = HEIGHT - MARGIN - ((value - min) / range) * (HEIGHT - 2 * MARGIN);
        return `${index === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
      })
      .join(' ');
  });
</script>

{#if path}
  <svg
    viewBox="0 0 {WIDTH} {HEIGHT}"
    preserveAspectRatio="none"
    class="h-9 w-full"
    aria-hidden="true"
  >
    <path
      d={path}
      fill="none"
      stroke={color}
      stroke-width="1.6"
      stroke-linejoin="round"
      stroke-linecap="round"
      vector-effect="non-scaling-stroke"
    />
  </svg>
{:else}
  <div class="h-9"></div>
{/if}
