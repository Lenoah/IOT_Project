<!--
  @component
  Message quand il n'y a rien à afficher.
  Props : icon, title, text, children.
-->
<script>
  let { icon: Icon, title, text = '', children } = $props();
</script>

<div
  class="flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-zinc-300 px-6 py-12 text-center dark:border-zinc-700"
>
  {#if Icon}
    <Icon size={28} class="text-zinc-400" aria-hidden="true" />
  {/if}
  <p class="font-medium">{title}</p>
  {#if text}
    <p class="max-w-md text-sm text-zinc-500 dark:text-zinc-400">{text}</p>
  {/if}
  {@render children?.()}
</div>
