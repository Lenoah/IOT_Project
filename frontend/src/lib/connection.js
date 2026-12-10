/** État du serveur → badge du bandeau (fonctions pures). */

const TONES = {
  neutral: 'text-zinc-600 bg-zinc-100 dark:bg-zinc-800 dark:text-zinc-300',
  success: 'text-emerald-700 bg-emerald-50 dark:bg-emerald-500/10 dark:text-emerald-300',
  danger: 'text-rose-700 bg-rose-50 dark:bg-rose-500/10 dark:text-rose-300',
};

/** { kind (icône : loading, connected, error), text, tone } selon /api/status. */
export function connectionBadge(status, unreachable) {
  if (unreachable) {
    return { kind: 'error', text: 'Serveur injoignable', tone: TONES.danger };
  }
  switch (status?.state) {
    case undefined:
    case 'starting':
    case 'connecting':
      return { kind: 'loading', text: 'Connexion à TTN…', tone: TONES.neutral };
    case 'connected':
      return { kind: 'connected', text: 'TTN connecté', tone: TONES.success };
    case 'misconfigured':
      return { kind: 'error', text: 'Configuration manquante', tone: TONES.danger };
    default:
      return { kind: 'error', text: 'Connexion TTN perdue', tone: TONES.danger };
  }
}

/** Indique si l'état mérite une alerte sous le bandeau. */
export function isTtnProblem(status) {
  return ['misconfigured', 'disconnected'].includes(status?.state);
}
