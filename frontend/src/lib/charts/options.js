/** Une fonction par graphique : réponse de l'API → options ECharts (fonctions pures). */
import { deviceColor, deviceLineType } from '../colors.js';
import { formatMeasure, formatTimeLabel } from '../format.js';
import { ALERT_COLOR, baseOption, themeColors, withGaps } from './echarts.js';

/** Courbe d'une grandeur (/api/series) : un état 0/1 est tracé en escalier. */
export function historyChartOption(data) {
  const base = baseOption();
  const metric = data.metric;
  const isState = metric.kind === 'state';
  const series = data.series.map((serie) => ({
    name: serie.name,
    type: 'line',
    step: isState ? 'end' : false,
    data: withGaps(serie.points),
    connectNulls: false,
    showSymbol: serie.points.length < 40,
    symbolSize: 5,
    color: deviceColor(serie.device_id),
    lineStyle: { width: 2, type: deviceLineType(serie.device_id) },
    emphasis: { focus: 'series' },
  }));
  // Plage normale et seuils : dessinés une seule fois, et pas pour un état.
  if (!isState) Object.assign(series[0], normalRangeArea(metric), alertLines(metric));

  return {
    ...base,
    legend: { show: false }, // remplacée par les cases à cocher de la vue
    grid: { ...base.grid, top: 24, bottom: 36 },
    tooltip: {
      ...base.tooltip,
      valueFormatter: (value) => formatMeasure(value, metric),
      axisPointer: { type: 'line', label: { formatter: (p) => formatTimeLabel(p.value, true) } },
    },
    yAxis: isState ? stateAxis(base.yAxis, metric) : { ...base.yAxis, name: metric.unit },
    dataZoom: [
      { type: 'inside' },
      { type: 'slider', height: 18, bottom: 4, borderColor: 'transparent', showDetail: false },
    ],
    series,
  };
}

/** Axe d'un état : 0 et 1 nommés par leurs libellés. */
function stateAxis(axis, metric) {
  const [whenFalse, whenTrue] = metric.states ?? ['Non', 'Oui'];
  return {
    ...axis,
    min: 0,
    max: 1,
    interval: 1,
    axisLabel: { ...axis.axisLabel, formatter: (value) => (value >= 1 ? whenTrue : whenFalse) },
  };
}

/** Bande grisée de la plage normale (config.yaml). */
function normalRangeArea(metric) {
  if (!metric.normal) return {};
  const colors = themeColors();
  return {
    markArea: {
      silent: true,
      itemStyle: { color: colors.band },
      label: {
        show: true,
        position: 'insideTopLeft',
        color: colors.muted,
        fontSize: 11,
        formatter: 'plage normale',
      },
      data: [[{ yAxis: metric.normal[0] }, { yAxis: metric.normal[1] }]],
    },
  };
}

/** Seuils d'alerte en pointillés. */
function alertLines(metric) {
  const thresholds = [metric.alert_above, metric.alert_below].filter((value) => value != null);
  if (!thresholds.length) return {};
  return {
    markLine: {
      silent: true,
      symbol: 'none',
      lineStyle: { color: ALERT_COLOR, type: 'dashed' },
      label: {
        formatter: "seuil d'alerte",
        color: ALERT_COLOR,
        fontSize: 11,
        position: 'insideEndTop',
      },
      data: thresholds.map((value) => ({ yAxis: value })),
    },
  };
}
