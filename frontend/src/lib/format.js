/** Mise en forme à la française : nombres, unités, dates, durées. */

const NBSP = '\u00a0'; // espace insécable : la valeur et son unité restent sur la même ligne
const numberFormats = new Map();

function numberFormat(decimals) {
  if (!numberFormats.has(decimals)) {
    const options = { minimumFractionDigits: decimals, maximumFractionDigits: decimals };
    numberFormats.set(decimals, new Intl.NumberFormat('fr-FR', options));
  }
  return numberFormats.get(decimals);
}

/** 27.014 → « 27,0 » ; valeur absente → « – ». */
export function formatNumber(value, decimals = 1) {
  if (value === null || value === undefined || Number.isNaN(value)) return '–';
  return numberFormat(decimals).format(value);
}

/** Valeur avec unité (« 27,0 °C »), ou libellé pour un état. `meta` : description de la grandeur. */
export function formatMeasure(value, meta) {
  if (meta?.kind === 'state') return formatState(value, meta);
  const text = formatNumber(value, meta?.decimals ?? 1);
  return meta?.unit ? `${text}${NBSP}${meta.unit}` : text;
}

/**
 * État 0/1 → « Aucune » / « Détectée ». Une valeur moyennée (longue période)
 * donne la part du temps à l'état vrai : « Détectée (25 %) ».
 */
export function formatState(value, meta) {
  if (value === null || value === undefined || Number.isNaN(value)) return '–';
  const [whenFalse, whenTrue] = meta?.states ?? ['Non', 'Oui'];
  if (value <= 0) return whenFalse;
  if (value >= 1) return whenTrue;
  return `${whenTrue} (${formatPercent(value, 0)})`;
}

/** Pourcentage : 0,9674 → « 96,7 % ». */
export function formatPercent(ratio, decimals = 1) {
  if (ratio === null || ratio === undefined) return '–';
  return `${formatNumber(ratio * 100, decimals)}${NBSP}%`;
}

/** « à l'instant », « il y a 2 min », « il y a 3 h »… (`now` en millisecondes). */
export function relativeTime(iso, now = Date.now()) {
  if (!iso) return 'jamais';
  const seconds = Math.max(0, (now - new Date(iso).getTime()) / 1000);
  if (seconds < 45) return "à l'instant";
  if (seconds < 3600) return `il y a ${Math.round(seconds / 60)} min`;
  if (seconds < 86400) return `il y a ${Math.round(seconds / 3600)} h`;
  return `il y a ${Math.round(seconds / 86400)} j`;
}

/** Durée lisible : 125 → « 2 min », 5400 → « 1 h 30 ». */
export function formatDuration(seconds) {
  if (seconds === null || seconds === undefined) return '–';
  if (seconds < 60) return `${Math.round(seconds)} s`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} min`;
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.round((seconds % 3600) / 60);
  return minutes ? `${hours} h ${String(minutes).padStart(2, '0')}` : `${hours} h`;
}

/** « 14:02 », ou « 26/11 14:02 » avec la date (axes des graphiques). */
export function formatTimeLabel(value, withDate = false) {
  const date = new Date(value);
  const time = date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
  if (!withDate) return time;
  const day = date.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit' });
  return `${day} ${time}`;
}
