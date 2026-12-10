<!--
  @component
  Racine : mise en page, page courante (#/…), état du serveur relu toutes les 10 s.
-->
<script>
  import { onMount } from 'svelte';
  import { api } from './lib/api.js';
  import { isTtnProblem } from './lib/connection.js';
  import { live, startLive } from './lib/live.svelte.js';
  import { applyTheme } from './lib/ui.svelte.js';
  import MobileNav from './layout/MobileNav.svelte';
  import { currentRoute } from './layout/routes.js';
  import Sidebar from './layout/Sidebar.svelte';
  import TopBar from './layout/TopBar.svelte';

  const STATUS_REFRESH_MS = 10_000;

  // « ?capture » (scripts/screenshots.sh) : sans flux temps réel, sinon Chrome headless attend sans fin.
  const captureMode = new URLSearchParams(window.location.search).has('capture');

  let route = $state(currentRoute());
  let status = $state(null);
  let unreachable = $state(false);

  async function loadStatus() {
    try {
      status = await api.status();
      unreachable = false;
    } catch {
      unreachable = true;
    }
  }

  onMount(() => {
    applyTheme();
    if (!captureMode) startLive();
    loadStatus();
    const statusTimer = setInterval(loadStatus, STATUS_REFRESH_MS);
    const onHashChange = () => (route = currentRoute());
    window.addEventListener('hashchange', onHashChange);

    return () => {
      clearInterval(statusTimer);
      window.removeEventListener('hashchange', onHashChange);
    };
  });
</script>

<div class="min-h-screen lg:pl-60">
  <Sidebar currentPath={route.path} uplinkCount={status?.uplink_count ?? null} />

  <TopBar {status} {unreachable} liveActive={live.connected || captureMode} />

  {#if isTtnProblem(status)}
    <div class="ttn-alert" role="alert">
      <b>Connexion à The Things Network impossible.</b>
      Vérifiez <code>TTN_API_KEY</code> dans .env et les journaux du serveur. Les données déjà enregistrées
      restent consultables.
    </div>
  {/if}

  <main class="mx-auto max-w-7xl px-4 pt-6 pb-28 sm:px-8 lg:pb-12">
    {#key route.path}
      <route.view />
    {/key}
  </main>

  <MobileNav currentPath={route.path} />
</div>

<style>
  .ttn-alert {
    margin: 1rem 2rem 0;
    border: 1px solid var(--color-rose-200);
    border-radius: 0.75rem;
    background: var(--color-rose-50);
    padding: 0.75rem 1rem;
    font-size: 0.875rem;
    color: var(--color-rose-800);
  }
</style>
