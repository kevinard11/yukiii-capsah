<script setup lang="ts">
import { isJoker, label } from "./cards";

defineProps<{ cards: number[]; title: string }>();
</script>

<template>
  <section v-if="cards.length" class="discarded">
    <strong>{{ title }} · {{ cards.length }}</strong>
    <div>
      <span v-for="c in cards" :key="c" :class="{ red: c % 2 === 0 }">
        <small>Dek {{ 1 + Math.floor(c / 54) }}</small>
        {{
          isJoker(c)
            ? c % 54 === 52
              ? "Joker merah"
              : "Joker hitam"
            : label(c)
        }}
      </span>
    </div>
  </section>
</template>

<style scoped>
.discarded {
  margin: 14px 0;
}
.discarded div {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 6px;
  color: #101719;
}
.discarded span {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: #fffaf0;
  padding: 4px 9px;
  border-radius: 6px;
  font: bold 18px Georgia;
}
small {
  color: #49564e;
  font: 600 12px system-ui;
}
</style>
