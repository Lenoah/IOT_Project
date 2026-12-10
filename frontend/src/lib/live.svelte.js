/**
 * Temps réel : flux SSE /api/stream (EventSource se reconnecte seul).
 * `clock` est une horloge partagée qui garde « il y a 2 min » à jour.
 */

const CLOCK_PERIOD_MS = 5000;

export const live = $state({ connected: false });
export const clock = $state({ now: Date.now() });
setInterval(() => (clock.now = Date.now()), CLOCK_PERIOD_MS);

const listeners = new Set();
let source = null;

/** Appelle `listener({ device_id, at, measures })` à chaque uplink ; renvoie le désabonnement. */
export function onLive(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Ouvre le flux, une seule fois pour toute l'application. */
export function startLive() {
  if (source) return;
  source = new EventSource('/api/stream');
  source.onopen = () => (live.connected = true);
  source.onerror = () => (live.connected = false);
  source.addEventListener('uplink', (message) => dispatch(message.data));
}

function dispatch(rawData) {
  let event;
  try {
    event = JSON.parse(rawData);
  } catch {
    return; // illisible : ignoré
  }
  for (const listener of listeners) listener(event);
}
