<!--
  @component
  Onglets en bas de l'écran sur téléphone.
  Props : currentPath.
-->
<script>
  import { ROUTES } from './routes.js';

  let { currentPath } = $props();
</script>

<nav class="mobile-nav" aria-label="Navigation">
  <ul class="grid" style:grid-template-columns="repeat({ROUTES.length}, 1fr)">
    {#each ROUTES as route (route.path)}
      {@const active = route.path === currentPath}
      <li>
        <a href="#/{route.path}" class:active aria-current={active ? 'page' : undefined}>
          <route.icon size={19} aria-hidden="true" />
          {route.label}
        </a>
      </li>
    {/each}
  </ul>
</nav>

<style>
  .mobile-nav {
    position: fixed;
    inset: auto 0 0 0;
    z-index: 20;
    border-top: 1px solid var(--color-zinc-200);
    background: rgb(255 255 255 / 0.95);
    backdrop-filter: blur(8px);
  }
  @media (min-width: 1024px) {
    .mobile-nav {
      display: none;
    }
  }
  :global(.dark) .mobile-nav {
    border-color: var(--color-zinc-800);
    background: rgb(24 24 27 / 0.95);
  }
  a {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.125rem;
    padding: 0.625rem 0;
    font-size: 11px;
    font-weight: 500;
    color: var(--color-zinc-500);
  }
  a.active {
    color: var(--color-accent-600);
  }
</style>
