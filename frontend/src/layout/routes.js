/** Pages et navigation par l'adresse (#/maintenant…). */
import { ChartLine, Gauge } from '@lucide/svelte';
import History from '../views/History.svelte';
import Now from '../views/Now.svelte';

export const ROUTES = [
  { path: 'maintenant', label: 'Maintenant', icon: Gauge, view: Now },
  { path: 'historique', label: 'Historique', icon: ChartLine, view: History },
];

/** Page de l'adresse actuelle ; inconnue → première page. */
export function currentRoute() {
  const path = window.location.hash.replace(/^#\/?/, '');
  return ROUTES.find((route) => route.path === path) ?? ROUTES[0];
}
