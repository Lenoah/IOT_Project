<!--
  @component
  Infobulle « ⓘ » (survol, clavier ou toucher).
  Props : text, label, align (« left » ou « right »).
-->
<script>
  import { Info } from '@lucide/svelte';

  let { text, label = 'Explication', align = 'left' } = $props();

  let open = $state(false);
  const tooltipId = `tip-${Math.random().toString(36).slice(2, 9)}`;
</script>

<span class="relative inline-flex align-middle">
  <button
    type="button"
    class="rounded-full text-zinc-400 hover:text-accent-600 dark:text-zinc-500 dark:hover:text-accent-500"
    aria-label={label}
    aria-describedby={open ? tooltipId : undefined}
    onmouseenter={() => (open = true)}
    onmouseleave={() => (open = false)}
    onfocus={() => (open = true)}
    onblur={() => (open = false)}
    onclick={() => (open = !open)}
  >
    <Info size={14} />
  </button>

  {#if open}
    <span
      id={tooltipId}
      role="tooltip"
      class="absolute top-6 z-30 w-64 rounded-xl border border-zinc-200 bg-white p-3 text-xs leading-relaxed font-normal text-zinc-600 shadow-lg dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300"
      class:left-0={align === 'left'}
      class:right-0={align === 'right'}
    >
      {text}
    </span>
  {/if}
</span>
