<!--
  @component
  Icône Lucide d'une grandeur, choisie par son nom dans config.yaml.
  Props : name, size.
-->
<script>
  import {
    Activity,
    Battery,
    Droplet,
    Droplets,
    Gauge,
    Leaf,
    Sun,
    Thermometer,
    Vibrate,
    Wind,
    Zap,
  } from '@lucide/svelte';

  let { name = 'activity', size = 16 } = $props();

  const ICONS = {
    activity: Activity,
    battery: Battery,
    droplet: Droplet,
    droplets: Droplets,
    gauge: Gauge,
    leaf: Leaf,
    sun: Sun,
    thermometer: Thermometer,
    vibrate: Vibrate,
    wind: Wind,
    zap: Zap,
  };

  let Icon = $derived(ICONS[name] ?? Activity);
</script>

<Icon {size} aria-hidden="true" />
