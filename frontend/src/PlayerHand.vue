<script setup lang="ts">
import { computed, ref } from "vue";
import { useTable } from "./store";
import { isJoker, label } from "./cards";
import Card from "./PlayingCard.vue";
const store = useTable();
const emit = defineEmits<{ choose: [card: number] }>();
const mode = ref<"manual" | "rank" | "suit">("manual");
const arranging = ref(false),
  source = ref<number>();
const cards = computed(() => {
  const hand = store.game?.hand || [];
  if (mode.value === "manual") return hand;
  const key = (c: number) =>
    mode.value === "suit" && !isJoker(c)
      ? ((c % 54) % 4) * 13 + Math.floor((c % 54) / 4)
      : c % 54;
  return [...hand].sort((a, b) => key(a) - key(b));
});
function move(to: number) {
  const from = source.value;
  source.value = undefined;
  if (from === undefined || from === to || store.busy) return;
  const order = [...cards.value];
  order.splice(to, 0, ...order.splice(from, 1));
  mode.value = "manual";
  store.send("arrange", { order });
}
function click(c: number, i: number) {
  if (!arranging.value) emit("choose", c);
  else if (source.value === undefined) source.value = i;
  else move(i);
}
</script>
<template>
  <div class="row hand-menu">
    <strong>Kartu · {{ cards.length }}</strong>
    <div>
      <button
        @click="
          arranging = !arranging;
          source = undefined;
          mode = 'manual';
        "
        :class="{ active: arranging }"
      >
        {{ arranging ? "Selesai" : "Susun" }}
      </button>
      <button
        v-if="!arranging"
        @click="mode = 'rank'"
        :class="{ active: mode === 'rank' }"
      >
        Angka
      </button>
      <button
        v-if="!arranging"
        @click="mode = 'suit'"
        :class="{ active: mode === 'suit' }"
      >
        Simbol
      </button>
      <button v-if="mode !== 'manual'" @click="mode = 'manual'">
        ↶ Kembali
      </button>
    </div>
  </div>
  <p v-if="arranging">Pilih kartu, lalu pilih posisi tujuannya.</p>
  <div class="hand">
    <button
      v-for="(c, i) in cards"
      :key="c"
      :draggable="mode === 'manual'"
      @dragstart="source = i"
      @dragover.prevent
      @drop.prevent="move(i)"
      @dragend="source = undefined"
      :aria-label="label(c) + ' dek ' + (1 + Math.floor(c / 54))"
      :aria-pressed="
        arranging ? source === i : store.selected.some((m) => m[0] === c)
      "
      @click="click(c, i)"
    >
      <Card
        :face="store.selected.find((m) => m[0] === c)?.[1] ?? c"
        :physical="c"
      />
    </button>
  </div>
</template>
<style scoped>
.hand-menu {
  flex-wrap: wrap;
}
.hand-menu button {
  padding: 7px 11px;
  margin: 2px;
}
</style>
