<!--
  @component
  Bloc animé affiché pendant un chargement.
  Props : class (taille, ex. « h-72 »).
-->
<script>
  let { class: sizeClass = 'h-24' } = $props();
</script>

<div
  class="animate-pulse rounded-2xl bg-zinc-200/70 dark:bg-zinc-800/70 {sizeClass}"
  aria-hidden="true"
></div>
