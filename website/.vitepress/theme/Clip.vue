<script setup lang="ts">
// A film without sound that plays by itself, when it is on the screen. No buttons: a click
// pauses it. Until it plays, only a loader.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { withBase } from "vitepress";

defineProps<{ src: string; label: string; ratio?: string }>();
const video = ref<HTMLVideoElement>();
const ready = ref(false);
let watcher: IntersectionObserver | undefined;
let paused = false; // by the user

// refused (an iPhone that saves its battery): no loader for ever, a click starts it
const play = () =>
  void video.value?.play().catch((e: DOMException) => {
    if (e.name === "NotAllowedError") ready.value = true;
  });

function toggle() {
  paused = !video.value!.paused;
  if (paused) video.value!.pause();
  else play();
}

onMounted(() => {
  const film = video.value!;
  film.muted = true; // the attribute is not enough for all browsers
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    paused = true;
    film.preload = "auto";
  }
  watcher = new IntersectionObserver(([seen]) => {
    if (!seen.isIntersecting) film.pause();
    else if (!paused) play();
  });
  watcher.observe(film);
});
onBeforeUnmount(() => watcher?.disconnect());
</script>

<template>
  <div class="clip" :style="{ aspectRatio: ratio ?? '16 / 9' }" :aria-busy="!ready">
    <video ref="video" :src="withBase(src)" :aria-label="label" :class="{ ready }" muted loop playsinline preload="none"
      @loadeddata="ready = true" @error="ready = true" @click="toggle" />
    <span v-if="!ready" class="loader" role="status" aria-label="Loading" />
  </div>
</template>

<style scoped>
.clip { position: relative; max-width: 100%; margin: 24px auto; overflow: hidden; border-radius: 12px; background: #0f172a; }
.clip video { display: block; width: 100%; height: 100%; opacity: 0; transition: opacity 0.3s; }
.clip video.ready { opacity: 1; }
.loader { position: absolute; inset: 0; width: 36px; height: 36px; margin: auto; border: 3px solid rgb(255 255 255 / 20%); border-top-color: #ffd43b; border-radius: 50%; animation: turn 0.8s linear infinite; }
@keyframes turn { to { transform: rotate(1turn); } }
</style>
