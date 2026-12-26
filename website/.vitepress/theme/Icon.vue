<script setup lang="ts">
import { icons, type IconName } from "./icons";
defineProps<{ name: IconName }>();
</script>

<template><span class="icon" aria-hidden="true" v-html="icons[name]" /></template>

<style scoped>
.icon { display: inline-flex; flex: none; width: 1.15em; height: 1.15em; }
.icon :deep(svg) { width: 100%; height: 100%; }
</style>
