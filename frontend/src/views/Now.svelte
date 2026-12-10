<!--
  @component
  Vue Maintenant : dernière valeur de chaque grandeur, nœud par nœud.
-->
<script>
  import { onMount } from 'svelte';
  import { RadioTower, ServerCrash } from '@lucide/svelte';
  import { api } from '../lib/api.js';
  import { registerDevices } from '../lib/colors.js';
  import { onLive } from '../lib/live.svelte.js';
  import NodeCard from '../components/nodes/NodeCard.svelte';
  import EmptyState from '../components/ui/EmptyState.svelte';
  import Skeleton from '../components/ui/Skeleton.svelte';

  const REFRESH_PERIOD_MS = 30_000;
  const RELOAD_DELAY_MS = 400;

  let devices = $state(null);
  let error = $state('');

  let summary = $derived(devices ? describeNetwork(devices) : 'Chargement…');

  async function loadDevices() {
    try {
      const response = await api.devices();
      registerDevices(response.devices.map((device) => device.device_id));
      devices = response.devices;
      error = '';
    } catch (e) {
      error = e.message;
    }
  }

  /** Phrase de synthèse : « 3 nœuds · 2 en ligne · 1 en attente de données ». */
  function describeNetwork(list) {
    const withData = list.filter((device) => device.measures.length > 0);
    const online = withData.filter((device) => device.status === 'online').length;
    const silent = withData.length - online;
    const waiting = list.length - withData.length;

    const parts = [`${list.length} nœud${list.length > 1 ? 's' : ''}`, `${online} en ligne`];
    if (silent) parts.push(`${silent} silencieux`);
    if (waiting) parts.push(`${waiting} en attente de données`);
    return parts.join(' · ');
  }

  onMount(() => {
    loadDevices();

    // Messages presque simultanés : un seul rechargement.
    let reloadTimer;
    const unsubscribe = onLive(() => {
      clearTimeout(reloadTimer);
      reloadTimer = setTimeout(loadDevices, RELOAD_DELAY_MS);
    });
    const refresh = setInterval(loadDevices, REFRESH_PERIOD_MS);

    return () => {
      unsubscribe();
      clearInterval(refresh);
      clearTimeout(reloadTimer);
    };
  });
</script>

<header class="page-header">
  <h1>Maintenant</h1>
  <p>{summary}</p>
</header>

{#if error && !devices}
  <EmptyState
    icon={ServerCrash}
    title="Serveur injoignable"
    text="Le backend ne répond pas ({error}). Vérifiez qu'il est lancé (make run)."
  >
    <button type="button" class="primary-button" onclick={loadDevices}>Réessayer</button>
  </EmptyState>
{:else if !devices}
  <div class="grid gap-5 lg:grid-cols-2">
    <Skeleton class="h-72" />
    <Skeleton class="h-72" />
  </div>
{:else if devices.length === 0}
  <EmptyState
    icon={RadioTower}
    title="Aucun message reçu pour l'instant"
    text="Dès qu'un nœud de l'application TTN enverra un message, il apparaîtra ici automatiquement."
  />
{:else}
  <div class="grid gap-5 lg:grid-cols-2">
    {#each devices as device (device.device_id)}
      <NodeCard {device} />
    {/each}
  </div>
{/if}
