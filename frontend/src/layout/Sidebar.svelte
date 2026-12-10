<!--
  @component
  Navigation latérale.
  Props : currentPath, uplinkCount.
-->
<script>
  import { RadioTower } from '@lucide/svelte';
  import { ROUTES } from './routes.js';

  let { currentPath, uplinkCount = null } = $props();
</script>

<nav class="sidebar" aria-label="Navigation principale">
  <a href="#/maintenant" class="mb-8 flex items-center gap-2.5 px-2">
    <span class="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-600 text-white">
      <RadioTower size={17} aria-hidden="true" />
    </span>
    <span class="leading-tight">
      <b class="block text-sm">LoRaWAN</b>
      <span class="text-xs text-zinc-500">iot-sensor-project</span>
    </span>
  </a>

  <ul class="grid gap-1">
    {#each ROUTES as route (route.path)}
      {@const active = route.path === currentPath}
      <li>
        <a
          href="#/{route.path}"
          class="nav-link"
          class:active
          aria-current={active ? 'page' : undefined}
        >
          <route.icon size={18} aria-hidden="true" />
          {route.label}
        </a>
      </li>
    {/each}
  </ul>

  {#if uplinkCount !== null}
    <p class="mt-auto px-2 text-xs text-zinc-400">
      {uplinkCount.toLocaleString('fr-FR')} messages enregistrés
    </p>
  {/if}
</nav>

<style>
  .sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    display: none;
    width: 15rem;
    flex-direction: column;
    border-right: 1px solid rgb(228 228 231 / 0.8);
    background: white;
    padding: 1.5rem 1rem;
  }
  @media (min-width: 1024px) {
    .sidebar {
      display: flex;
    }
  }
  :global(.dark) .sidebar {
    border-color: var(--color-zinc-800);
    background: var(--color-zinc-900);
  }
  .nav-link {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    border-radius: 0.75rem;
    padding: 0.5rem 0.75rem;
    font-size: 0.875rem;
    font-weight: 500;
    color: var(--color-zinc-600);
  }
  .nav-link:hover {
    background: var(--color-zinc-100);
  }
  .nav-link.active {
    background: var(--color-accent-50);
    color: var(--color-accent-700);
  }
  :global(.dark) .nav-link {
    color: var(--color-zinc-400);
  }
  :global(.dark) .nav-link:hover {
    background: var(--color-zinc-800);
  }
  :global(.dark) .nav-link.active {
    background: rgb(99 102 241 / 0.1);
    color: var(--color-accent-500);
  }
</style>
