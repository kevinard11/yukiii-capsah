<script setup lang="ts">
import DiscardedCards from "./DiscardedCards.vue";
import { computed, ref } from "vue";
import type { Event } from "./store";
import { label, isJoker } from "./cards";
import Replay from "./MatchReplay.vue";
const props = defineProps<{
  events: Event[];
  names: string[];
  done: boolean;
  manual: number[];
  automatic: number[];
}>();
const round = ref<number>();
const rounds = computed(() =>
  Array.from(new Set(props.events.map((e) => e.round))).reverse(),
);
const steps = computed(() =>
  props.events.filter((e) => !round.value || e.round === round.value),
);
const played = computed(() =>
  steps.value.flatMap((e) => e.moves).sort((a, b) => a[1] - b[1]),
);
const signs = ["Batu", "Gunting", "Kertas"];
</script>
<template>
  <button v-if="round" @click="round = undefined">← Semua putaran</button>
  <h3>
    {{ round ? "Putaran " + round : "Seluruh pertandingan" }} ·
    {{ played.length }} kartu keluar
  </h3>
  <div class="summary">
    <span
      v-for="[card, face] in played"
      :key="card"
      :class="{ red: face % 2 === 0 }"
      :title="'Dek ' + (1 + Math.floor(card / 54))"
      >{{ isJoker(card) ? "★" : "" }}{{ label(face) }}</span
    >
  </div>
  <p v-if="!played.length">Belum ada kartu keluar.</p>
  <DiscardedCards title="Dibuang manual" :cards="manual" />
  <DiscardedCards title="Dibuang otomatis" :cards="automatic" />
  <template v-if="round">
    <Replay v-if="done" :events="steps" :names="names" />
    <ol>
      <li v-for="(e, i) in steps" :key="i">
        <strong>{{ names[e.player] }}</strong> · {{ e.label }}
        <span v-if="e.autoSkipped">
          · Lewat otomatis: {{ e.autoSkipped.map((p) => names[p]).join(", ") }}
        </span>
        <span v-if="e.skipped">
          · Lewat: {{ e.skipped.map((p) => names[p]).join(", ") }}</span
        >
        <div v-if="e.offered" class="summary">
          <span :class="{ red: e.offered[1] % 2 === 0 }"
            >{{ isJoker(e.offered[0]) && !isJoker(e.offered[1]) ? "★" : ""
            }}{{ label(e.offered[1]) }}</span
          >
        </div>
        <span v-if="e.signs">
          {{ e.signs.map((s) => signs[s]).join(" vs ") }} ·
          {{
            e.winner === undefined ? "Seri" : names[e.winner] + " menang"
          }}</span
        >
        <div class="summary">
          <span
            v-for="[card, face] in e.moves"
            :key="card"
            :class="{ red: face % 2 === 0 }"
            >{{ isJoker(card) ? "★" : "" }}{{ label(face) }}</span
          >
        </div>
      </li>
    </ol>
  </template>
  <template v-else
    ><button class="row full" v-for="n in rounds" :key="n" @click="round = n">
      <strong>Putaran {{ n }}</strong
      ><span>{{ events.filter((e) => e.round === n).length }} langkah →</span>
    </button></template
  >
</template>
<style scoped>
.summary {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
  margin: 10px 0 18px;
  color: #101719;
}
.summary span {
  background: #fffaf0;
  border-radius: 5px;
  padding: 4px 8px;
  font: 700 19px Georgia;
}
li {
  margin: 12px 0;
}
</style>
