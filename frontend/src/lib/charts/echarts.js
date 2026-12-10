/** Réglages communs des graphiques ECharts (seules les briques utilisées sont importées). */
import * as echarts from 'echarts/core';
import { LineChart } from 'echarts/charts';
import {
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  MarkAreaComponent,
  MarkLineComponent,
  TooltipComponent,
} from 'echarts/components';
import { SVGRenderer } from 'echarts/renderers';

echarts.use([
  LineChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  MarkAreaComponent,
  MarkLineComponent,
  DataZoomComponent,
  SVGRenderer,
]);

export { echarts };

/** Couleur des seuils d'alerte. */
export const ALERT_COLOR = '#e11d48';

/** Variable CSS du thème courant (app.css). */
function cssVariable(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/** Couleurs du thème courant, pour tous les graphiques. */
export function themeColors() {
  return {
    text: cssVariable('--chart-text'),
    muted: cssVariable('--chart-muted'),
    grid: cssVariable('--chart-grid'),
    axis: cssVariable('--chart-axis'),
    background: cssVariable('--chart-bg'),
    band: cssVariable('--chart-band'),
  };
}

/** Options de base (police, couleurs, infobulle, axes), complétées par chaque graphique. */
export function baseOption() {
  const colors = themeColors();
  return {
    textStyle: { fontFamily: 'Inter Variable, system-ui, sans-serif', color: colors.text },
    animationDuration: 400,
    grid: { left: 8, right: 16, top: 28, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis',
      backgroundColor: colors.background,
      borderColor: colors.axis,
      textStyle: { color: colors.text, fontSize: 12 },
      extraCssText: 'border-radius: 10px; box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);',
    },
    legend: {
      top: 0,
      left: 0,
      icon: 'roundRect',
      itemWidth: 14,
      itemHeight: 4,
      textStyle: { color: colors.text },
    },
    xAxis: {
      type: 'time',
      axisLine: { lineStyle: { color: colors.axis } },
      axisTick: { show: false },
      axisLabel: { color: colors.muted, hideOverlap: true },
      splitLine: { show: false },
    },
    yAxis: {
      type: 'value',
      scale: true,
      axisLabel: { color: colors.muted },
      splitLine: { lineStyle: { color: colors.grid } },
      nameTextStyle: { color: colors.muted, align: 'left' },
    },
  };
}

/**
 * Coupe la courbe pendant les silences d'un nœud, pour ne pas tracer de valeurs
 * jamais mesurées : un point vide après un écart > 3 × l'écart habituel (min. 5 min).
 */
export function withGaps(points) {
  if (points.length < 3) return points;

  const gaps = points.slice(1).map((point, index) => timeBetween(points[index], point));
  const typicalGap = [...gaps].sort((a, b) => a - b)[Math.floor(gaps.length / 2)];
  const breakAfter = Math.max(3 * typicalGap, 5 * 60 * 1000);

  const result = [points[0]];
  for (let index = 1; index < points.length; index++) {
    if (timeBetween(points[index - 1], points[index]) > breakAfter) {
      result.push([points[index - 1][0], null]);
    }
    result.push(points[index]);
  }
  return result;
}

function timeBetween(earlier, later) {
  return new Date(later[0]) - new Date(earlier[0]);
}
