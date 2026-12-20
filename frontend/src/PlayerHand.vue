<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useTable } from "./store";
import { insertCards, isJoker, label } from "./cards";
import Card from "./PlayingCard.vue";
const store = useTable();
const emit = defineEmits<{ choose: [card: number] }>();
const mode = ref<"manual" | "rank" | "suit">("manual");
const arranging = ref(false);
const picked = ref<number[]>([]);
const placing = ref(false);
const dragging = ref<number[]>([]);
const marker = ref<{ index: number; after: boolean }>();
const cards = computed(() => {
  const hand = store.game?.hand || [];
  if (mode.value === "manual") return hand;
  const key = (c: number) =>
    mode.value === "suit" && !isJoker(c)
      ? ((c % 54) % 4) * 13 + Math.floor((c % 54) / 4)
      : c % 54;
  return [...hand].sort((a, b) => key(a) - key(b));
});
const selection = computed(() =>
  arranging.value ? picked.value : store.selected.map(([c]) => c),
);

function endDrag() {
  dragging.value = [];
  marker.value = undefined;
}
function clear() {
  picked.value = [];
  placing.value = false;
  endDrag();
}
watch(() => store.game?.version, clear);

function move(group: number[], gap: number) {
  if (!group.length || store.busy || mode.value !== "manual") return;
  const order = insertCards(cards.value, group, gap);
  clear();
  if (order.some((c, i) => cards.value[i] !== c))
    store.send("arrange", { order });
}
function click(c: number, i: number) {
  if (!arranging.value) return emit("choose", c);
  if (placing.value) return move(picked.value, i);
  picked.value = picked.value.includes(c)
    ? picked.value.filter((id) => id !== c)
    : [...picked.value, c];
}
function drag(event: DragEvent, card: number) {
  dragging.value = selection.value.includes(card)
    ? [...selection.value]
    : [card];
  event.dataTransfer?.setData("text/plain", "Capsah");
}
function destination(event: DragEvent, index: number) {
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
  const after = event.clientX >= box.left + box.width / 2;
  marker.value = { index, after };
  return index + Number(after);
}
</script>
<template>
  <div class="row hand-menu">
    <strong>Kartu · {{ cards.length }}</strong>
    <div>
      <button
        @click="
          arranging = !arranging;
          clear();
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
  <div v-if="arranging" class="arrange-bar">
    <template v-if="placing">
      <p>
        Ketuk kartu tujuan untuk menyisipkan {{ picked.length }} kartu di
        depannya.
      </p>
      <button @click="placing = false">Ubah pilihan</button>
      <button
        class="gold"
        :disabled="store.busy"
        @click="move(picked, cards.length)"
      >
        Ke akhir
      </button>
    </template>
    <template v-else>
      <p>
        Pilih satu atau beberapa kartu. Seret ke sela kartu, atau tekan
        Pindahkan.
      </p>
      <button :disabled="!picked.length" @click="clear">Batal pilih</button>
      <button
        class="gold"
        :disabled="!picked.length || store.busy"
        @click="placing = true"
      >
        Pindahkan ({{ picked.length }})
      </button>
    </template>
  </div>
  <div class="hand" :class="{ placing }">
    <button
      v-for="(c, i) in cards"
      :key="c"
      :draggable="mode === 'manual' && !store.busy && !placing"
      @dragstart="drag($event, c)"
      @dragover.prevent="dragging.length && destination($event, i)"
      @drop.prevent="
        move(dragging, destination($event, i));
        endDrag();
      "
      @dragend="endDrag"
      :class="{
        before: marker?.index === i && !marker.after,
        after: marker?.index === i && marker.after,
      }"
      :aria-label="label(c) + ' dek ' + (1 + Math.floor(c / 54))"
      :aria-pressed="selection.includes(c)"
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
.hand-menu button,
.arrange-bar button {
  padding: 7px 11px;
  margin: 2px;
}
.arrange-bar {
  text-align: center;
  margin-top: 10px;
}
.hand button {
  position: relative;
}
.hand button[draggable="true"] {
  cursor: grab;
}
.hand .before::before,
.hand .after::after,
.placing button:hover::before {
  content: "";
  position: absolute;
  top: -4px;
  bottom: -4px;
  width: 4px;
  background: var(--gold);
  border-radius: 5px;
  box-shadow: 0 0 10px #ffce68;
  z-index: 4;
  pointer-events: none;
}
.hand .before::before,
.placing button:hover::before {
  left: -3px;
}
.hand .after::after {
  right: -3px;
}
</style>
