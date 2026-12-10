<!--
  @component
  Octets bruts d'un message non décodé par TTN, et leur lecture en texte si possible.
  Props : hex (« 68 65 6C 6C 6F »), text (« hello » ou null).
-->
<script>
  let { hex, text } = $props();
</script>

<div class="rounded-xl border border-dashed border-zinc-300 p-4 dark:border-zinc-700">
  <p class="text-sm text-zinc-600 dark:text-zinc-300">
    Ce nœud émet, mais ses messages ne sont pas décodés par TTN (pas de payload formatter, ou
    message de test).
  </p>

  {#if hex}
    <dl class="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
      <dt class="text-zinc-500">Octets</dt>
      <dd class="font-mono">{hex}</dd>
      {#if text}
        <dt class="text-zinc-500">Texte</dt>
        <dd class="font-mono">« {text} »</dd>
      {/if}
    </dl>
  {/if}
</div>
