/** Appels à l'API du backend (même adresse que la page : pas de CORS). */

/** GET /api{path} → JSON. Lève une Error avec le message du serveur en cas d'échec. */
async function get(path, params = {}) {
  const url = buildUrl(path, params);
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(await readErrorMessage(response));
  }
  return response.json();
}

/** Adresse complète, sans les paramètres vides. */
function buildUrl(path, params) {
  const url = new URL(`/api${path}`, window.location.origin);
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      url.searchParams.set(key, String(value));
    }
  }
  return url;
}

/** Message d'erreur de FastAPI (« detail »), sinon le code HTTP. */
async function readErrorMessage(response) {
  try {
    const body = await response.json();
    if (typeof body.detail === 'string') return body.detail;
  } catch {
    // corps absent ou non JSON
  }
  return `Erreur ${response.status}`;
}

/** Période de l'interface (« 24h »… ou « custom » avec start/end) → paramètres d'adresse. */
export function rangeParams(range) {
  if (range?.period === 'custom') {
    return { start: range.start, end: range.end };
  }
  return { period: range?.period ?? '24h' };
}

/** ['a', 'b'] → « a,b » */
function devicesParam(devices) {
  return devices?.length ? devices.join(',') : undefined;
}

export const api = {
  status: () => get('/status'),
  devices: () => get('/devices'),
  metrics: () => get('/metrics'),
  series: (metric, range, devices) =>
    get('/series', { metric, devices: devicesParam(devices), ...rangeParams(range) }),
};

/** Lien de téléchargement de l'export ('csv' ou 'json') avec les filtres courants. */
export function exportUrl(format, range, devices) {
  const params = { format, devices: devicesParam(devices), ...rangeParams(range) };
  return buildUrl('/export', params).toString();
}
