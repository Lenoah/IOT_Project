/** Thème clair/sombre, mémorisé dans le navigateur (préférence du système à la 1re visite). */

const THEME_STORAGE_KEY = 'theme';

function initialDarkMode() {
  const stored = localStorage.getItem(THEME_STORAGE_KEY);
  if (stored) return stored === 'dark';
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

export const ui = $state({
  dark: initialDarkMode(),
});

/** Classe « dark » sur <html>. */
export function applyTheme() {
  document.documentElement.classList.toggle('dark', ui.dark);
}

export function toggleTheme() {
  ui.dark = !ui.dark;
  localStorage.setItem(THEME_STORAGE_KEY, ui.dark ? 'dark' : 'light');
  applyTheme();
}
