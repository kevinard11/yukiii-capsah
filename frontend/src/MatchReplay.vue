<script setup lang="ts">
import { computed, ref } from "vue";
import type { Event } from "./store";
import Card from "./PlayingCard.vue";
const props = defineProps<{ events: Event[]; names: string[] }>();
const index = ref(0);
const current = computed(() => props.events[index.value]);
</script>
<template>
  <div v-if="current" class="replay">
    <p>
      Langkah {{ index + 1 }} / {{ events.length }} · Putaran
      {{ current.round }}
    </p>
    <h3>{{ names[current.player] }} · {{ current.label }}</h3>
    <Card v-for="[c, f] in current.moves" :key="c" :face="f" :physical="c" />
    <div class="row">
      <button :disabled="index === 0" @click="index--">←</button>
      <input
        type="range"
        aria-label="Langkah"
        min="0"
        :max="events.length - 1"
        v-model.number="index"
      />
      <button :disabled="index === events.length - 1" @click="index++">
        →
      </button>
    </div>
  </div>
</template>
<style scoped>
.replay {
  --cw: min(13vw, 70px);
  text-align: center;
  margin-bottom: 20px;
}
.row {
  margin-top: 20px;
}
</style>
