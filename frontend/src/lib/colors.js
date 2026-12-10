/**
 * Couleur et trait de chaque nœud, identiques dans toutes les vues.
 * La couleur n'est jamais le seul indice (accessibilité).
 */

const PALETTE = ['#6366f1', '#14b8a6', '#f59e0b', '#ec4899', '#0ea5e9', '#84cc16', '#a855f7'];
const LINE_TYPES = ['solid', 'dashed', 'dotted'];

const registry = new Map();

/** Ordre alphabétique : un nœud garde sa couleur quelle que soit la vue ouverte en premier. */
export function registerDevices(deviceIds) {
  for (const id of [...deviceIds].sort()) rankOf(id);
}

function rankOf(deviceId) {
  if (!registry.has(deviceId)) registry.set(deviceId, registry.size);
  return registry.get(deviceId);
}

export const deviceColor = (deviceId) => PALETTE[rankOf(deviceId) % PALETTE.length];
export const deviceLineType = (deviceId) => LINE_TYPES[rankOf(deviceId) % LINE_TYPES.length];

/** stroke-dasharray SVG équivalent au trait ECharts du nœud. */
export function deviceDashArray(deviceId) {
  const dashes = { solid: 'none', dashed: '5 3', dotted: '1.5 2.5' };
  return dashes[deviceLineType(deviceId)];
}
