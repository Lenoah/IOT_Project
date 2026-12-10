<!--
  @component
  Carte de section avec titre, sous-titre et actions.
  Props : title, subtitle, actions, children.
-->
<script>
  let { title, subtitle = '', actions, children } = $props();
</script>

<section
  class="rounded-2xl border border-zinc-200/80 bg-white p-5 sm:p-6 dark:border-zinc-800 dark:bg-zinc-900"
>
  <header class="mb-4 flex flex-wrap items-start justify-between gap-3">
    <div>
      <h2 class="text-sm font-semibold">{title}</h2>
      {#if subtitle}
        <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">{subtitle}</p>
      {/if}
    </div>
    {#if actions}
      <div class="flex flex-wrap items-center gap-2">{@render actions()}</div>
    {/if}
  </header>

  {@render children?.()}
</section>
