<!--
  @component
  Pied de carte : f_cnt, messages sur 24 h, rythme, SF, RSSI.
  Props : device.
-->
<script>
  import { Radio } from '@lucide/svelte';
  import { formatDuration, formatNumber } from '../../lib/format.js';

  let { device } = $props();

  let items = $derived(
    [
      { label: 'f_cnt', value: device.last.f_cnt ?? '–' },
      { label: '24 h', value: `${device.last_24h} msg` },
      device.interval_s && { label: 'rythme', value: `~${formatDuration(device.interval_s)}` },
      { label: 'SF', value: device.last.sf ?? '–' },
      {
        label: 'RSSI',
        icon: Radio,
        value: device.last.rssi !== null ? `${formatNumber(device.last.rssi, 0)} dBm` : '–',
      },
    ].filter(Boolean),
  );
</script>

<dl class="flex flex-wrap gap-x-5 gap-y-1 tabular">
  {#each items as item (item.label)}
    <div class="flex items-center gap-1">
      <dt class="flex items-center gap-1">
        {#if item.icon}<item.icon size={12} aria-hidden="true" />{/if}
        {item.label}
      </dt>
      <dd class="font-medium text-zinc-700 dark:text-zinc-200">{item.value}</dd>
    </div>
  {/each}
</dl>
