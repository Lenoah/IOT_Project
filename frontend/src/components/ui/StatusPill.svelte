<!--
  @component
  Pastille d'état d'un nœud (icône + texte, jamais la couleur seule).
  Props : kind (« online », « silent » ou « waiting »).
-->
<script>
  import { CircleCheck, CircleDashed, MoonStar } from '@lucide/svelte';

  let { kind = 'online' } = $props();

  const STATES = {
    online: {
      icon: CircleCheck,
      label: 'En ligne',
      tone: 'bg-emerald-50 text-emerald-700 ring-emerald-600/15 dark:bg-emerald-500/10 dark:text-emerald-300',
    },
    silent: {
      icon: MoonStar,
      label: 'Silencieux',
      tone: 'bg-amber-50 text-amber-800 ring-amber-600/20 dark:bg-amber-500/10 dark:text-amber-300',
    },
    waiting: {
      icon: CircleDashed,
      label: 'En attente de données',
      tone: 'bg-zinc-100 text-zinc-600 ring-zinc-500/15 dark:bg-zinc-800 dark:text-zinc-300',
    },
  };

  let state = $derived(STATES[kind] ?? STATES.waiting);
</script>

<span
  class="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset {state.tone}"
>
  <state.icon size={13} aria-hidden="true" />
  {state.label}
</span>
