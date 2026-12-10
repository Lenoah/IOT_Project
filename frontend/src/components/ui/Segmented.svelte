<!--
  @component
  Sélecteur segmenté, accessible au clavier comme des boutons radio.
  Props : options ([{ value, label }]), bind:value, label.
-->
<script>
  let { options, value = $bindable(), label = 'Choix' } = $props();
</script>

<div
  role="radiogroup"
  aria-label={label}
  class="inline-flex rounded-xl bg-zinc-100 p-1 dark:bg-zinc-800"
>
  {#each options as option (option.value)}
    {@const selected = value === option.value}
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      onclick={() => (value = option.value)}
      class="rounded-lg px-3 py-1.5 text-xs font-medium transition"
      class:selected
    >
      {option.label}
    </button>
  {/each}
</div>

<style>
  button {
    color: var(--color-zinc-500);
  }
  button:hover {
    color: var(--color-zinc-900);
  }
  button.selected {
    background: white;
    color: var(--color-zinc-900);
    box-shadow: 0 1px 2px rgb(0 0 0 / 0.05);
  }
  :global(.dark) button:hover,
  :global(.dark) button.selected {
    color: white;
  }
  :global(.dark) button.selected {
    background: var(--color-zinc-950);
  }
</style>
