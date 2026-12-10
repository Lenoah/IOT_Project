<!--
  @component
  Bandeau : connexion à TTN, dernier message, thème clair/sombre.
  Props : status (/api/status), unreachable, liveActive.
-->
<script>
  import { LoaderCircle, Moon, Sun, Wifi, WifiOff } from '@lucide/svelte';
  import { connectionBadge } from '../lib/connection.js';
  import { relativeTime } from '../lib/format.js';
  import { clock } from '../lib/live.svelte.js';
  import { toggleTheme, ui } from '../lib/ui.svelte.js';

  let { status, unreachable, liveActive } = $props();

  const BADGE_ICONS = {
    loading: LoaderCircle,
    connected: Wifi,
    error: WifiOff,
  };

  let badge = $derived(connectionBadge(status, unreachable));
  let BadgeIcon = $derived(BADGE_ICONS[badge.kind]);
</script>

<header class="top-bar">
  <span class="font-semibold lg:hidden">LoRaWAN</span>

  <div class="flex items-center gap-2">
    <span
      class="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium {badge.tone}"
    >
      <BadgeIcon
        size={14}
        class={badge.kind === 'loading' ? 'animate-spin' : ''}
        aria-hidden="true"
      />
      {badge.text}
    </span>
    {#if status?.last_message_at}
      <span class="hidden text-xs text-zinc-500 sm:inline">
        dernier message {relativeTime(status.last_message_at, clock.now)}
      </span>
    {/if}
    {#if status && !liveActive}
      <span class="text-xs text-amber-700 dark:text-amber-400">
        temps réel interrompu, reconnexion…
      </span>
    {/if}
  </div>

  <div class="flex items-center gap-1">
    <button
      type="button"
      class="bar-button"
      onclick={toggleTheme}
      aria-label={ui.dark ? 'Passer en thème clair' : 'Passer en thème sombre'}
    >
      {#if ui.dark}<Sun size={17} />{:else}<Moon size={17} />{/if}
    </button>
  </div>
</header>

<style>
  .top-bar {
    position: sticky;
    top: 0;
    z-index: 20;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    border-bottom: 1px solid rgb(228 228 231 / 0.6);
    background: rgb(250 250 250 / 0.8);
    backdrop-filter: blur(8px);
    padding: 0.75rem 2rem;
  }
  :global(.dark) .top-bar {
    border-color: rgb(39 39 42 / 0.6);
    background: rgb(9 9 11 / 0.8);
  }
  .bar-button {
    display: flex;
    align-items: center;
    gap: 0.375rem;
    border-radius: 0.75rem;
    padding: 0.5rem 0.625rem;
    font-size: 0.75rem;
    font-weight: 500;
    color: var(--color-zinc-600);
  }
  .bar-button:hover {
    background: rgb(228 228 231 / 0.6);
  }
  :global(.dark) .bar-button {
    color: var(--color-zinc-300);
  }
  :global(.dark) .bar-button:hover {
    background: var(--color-zinc-800);
  }
</style>
