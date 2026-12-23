<script setup lang="ts">
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { useTable } from "./store";
import { insertCards, isJoker, label } from "./cards";
import Card from "./PlayingCard.vue";
const store = useTable();
const emit = defineEmits<{
  choose: [card: number];
  useCards: [cards: number[]];
  hide: [];
}>();
const mode = ref<"manual" | "rank" | "suit">("manual");
const arranging = ref(false);
const picked = ref<number[]>([]);
const placing = ref(false);
const dragging = ref<number[]>([]);
const marker = ref<{ index: number; after: boolean }>();

const groups = computed(() => store.game?.groups ?? {});
const decks = computed(() =>
  [...new Set(Object.values(groups.value))].sort((a, b) => a - b),
);
const groupOf = (card: number) => groups.value[card] ?? 0;
const hand = computed(() => store.game?.hand ?? []);
const nextDeck = computed(() =>
  Array.from({ length: 81 }, (_, i) => i + 1).find(
    (n) => !decks.value.includes(n),
  ),
);
async function separate(group: number) {
  await store.send("group", { order: selection.value, group });
  if (!store.error) {
    if (store.game?.preparing) store.cancelHint();
    clear();
  }
}
const sortedHand = computed(() => {
  const hand = store.game?.hand ?? [];
  if (mode.value === "manual") return hand;
  const key = (c: number) =>
    mode.value === "suit" && !isJoker(c)
      ? ((c % 54) % 4) * 13 + Math.floor((c % 54) / 4)
      : c % 54;
  return [...hand].sort((a, b) => key(a) - key(b));
});
// Setiap dek mempertahankan urutan manual saat mode sortir dimatikan.
const piles = computed(() =>
  [0, ...decks.value].map((id) => ({
    id,
    cards: sortedHand.value.filter((c) => groupOf(c) === id),
  })),
);
// Tangan besar dibagi menjadi baris pendek agar sudut kartu tetap terbaca.
const tray = ref<HTMLElement>();
const width = ref(0);
let observer: ResizeObserver;
onMounted(() => {
  observer = new ResizeObserver(([entry]) => {
    width.value = Math.floor(entry.contentRect.width);
  });
  observer.observe(tray.value!);
});
onUnmounted(() => observer.disconnect());
const compact = computed(
  () =>
    width.value > 0 &&
    cards.value.length * 11 + piles.value.length * 25 > width.value,
);
const sections = computed(() => {
  if (!compact.value) return piles.value;
  const capacity = Math.max(1, Math.floor((width.value - 18) / 11));
  return piles.value.flatMap((pile) => {
    const lines = Math.max(1, Math.ceil(pile.cards.length / capacity));
    const size = Math.ceil(pile.cards.length / lines);
    return Array.from({ length: lines }, (_, i) => ({
      id: pile.id,
      cards: pile.cards.slice(i * size, (i + 1) * size),
    }));
  });
});
const cards = computed(() => piles.value.flatMap((p) => p.cards));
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
watch(
  () => store.game?.version,
  () => {
    picked.value = picked.value.filter((id) => hand.value.includes(id));
    if (!picked.value.length) clear();
  },
);

function move(group: number[], gap: number, target = groupOf(group[0])) {
  if (!group.length || store.busy || mode.value !== "manual") return;
  // Sisipkan pada urutan fisik tanpa mengubah urutan kartu lain.
  const next = cards.value[gap];
  const anchor =
    next !== undefined && groupOf(next) === target ? next : undefined;
  const order = insertCards(
    hand.value,
    group,
    anchor === undefined ? hand.value.length : hand.value.indexOf(anchor),
  );
  const changed = group.filter((c) => groupOf(c) !== target);
  clear();
  if (changed.length || order.some((c, i) => hand.value[i] !== c))
    store.send("arrange", { order, regroup: changed, group: target });
}
function toggleArrange() {
  // Pilihan susun lintas tumpukan bisa langsung dipakai setelah Selesai.
  if (arranging.value && picked.value.length && !store.game?.offer) {
    if (picked.value.length <= 5) emit("useCards", [...picked.value]);
    else
      store.error = "Susunan disimpan. Pilih maksimal 5 kartu untuk dimainkan.";
  }
  const suggested =
    !arranging.value && store.game?.preparing && store.hintIndex
      ? selection.value
      : [];
  arranging.value = !arranging.value;
  clear();
  if (suggested.length) {
    picked.value = suggested;
    store.cancelHint();
  }
  mode.value = "manual";
}
function click(c: number, i: number) {
  if (!arranging.value) return emit("choose", c);
  if (placing.value) return move(picked.value, i, groupOf(c));
  picked.value = picked.value.includes(c)
    ? picked.value.filter((id) => id !== c)
    : [...picked.value, c];
}
function drag(event: DragEvent, card: number) {
  dragging.value = selection.value.includes(card)
    ? selection.value.filter((c) => cards.value.includes(c))
    : [card];
  event.dataTransfer?.setData("text/plain", "Capsah");
}
// Area kosong di luar kartu tetap menjadi tujuan, termasuk saat tangan
// membungkus ke beberapa baris. Kedua tepi selalu merujuk ke ujung tangan.
function edge(event: DragEvent) {
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
  const after = event.clientX >= box.left + box.width / 2;
  marker.value = { index: after ? cards.value.length - 1 : 0, after };
  return after ? cards.value.length : 0;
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
    <strong>Kartu · {{ hand.length }}</strong>
    <span v-if="decks.length && !arranging" class="combined">
      {{
        store.selected.length
          ? store.selected.map(([, face]) => label(face)).join(" · ")
          : "Pilih kartu dari dek mana saja"
      }}
    </span>
    <button v-if="hand.length" class="cover-hand" @click="emit('hide')">
      Balik kartu
    </button>
    <div>
      <button @click="toggleArrange" :class="{ active: arranging }">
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
    </template>
    <template v-else>
      <p>
        Pilih lintas dek lalu tekan Selesai untuk bermain, atau Pindahkan untuk
        menyusun.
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
    <button
      v-if="picked.length && nextDeck"
      @click="separate(nextDeck)"
      :disabled="store.busy"
    >
      + Dek baru
    </button>
    <select
      v-if="picked.length && decks.length"
      aria-label="Pindah ke dek"
      :disabled="store.busy"
      @change="separate(Number(($event.target as HTMLSelectElement).value))"
    >
      <option value="" disabled selected>Pindah ke…</option>
      <option v-for="id in [0, ...decks]" :key="id" :value="id">
        {{ id ? "Dek " + id : "Utama" }}
      </option>
    </select>
    <div v-if="picked.length" class="edge-buttons">
      <button :disabled="store.busy" @click="move(picked, 0)">← Ke awal</button>
      <button :disabled="store.busy" @click="move(picked, cards.length)">
        Ke akhir
      </button>
    </div>
  </div>
  <div
    class="hand"
    ref="tray"
    :style="{ '--total': Math.max(1, cards.length), '--decks': piles.length }"
    :class="{
      compact,
      placing,
      dragging: dragging.length,
      grouped: decks.length,
    }"
    @dragover.self.prevent="dragging.length && edge($event)"
    @drop.self.prevent="
      move(dragging, edge($event));
      endDrag();
    "
  >
    <span v-if="dragging.length" class="edge left" aria-hidden="true">←</span>
    <span v-if="dragging.length" class="edge right" aria-hidden="true">→</span>
    <div
      v-for="(pile, idx) in sections"
      :key="pile.id + '-' + idx"
      class="hand-pile"
      :data-deck="pile.id"
      :style="{
        '--gaps': Math.max(0, pile.cards.length - 1),
        '--size': Math.max(1, pile.cards.length),
      }"
    >
      <span class="pile-name" v-if="decks.length">{{
        pile.id ? "Dek " + pile.id : "Utama"
      }}</span>
      <button
        v-for="c in pile.cards"
        :key="c"
        :draggable="mode === 'manual' && !store.busy && !placing"
        @dragstart="drag($event, c)"
        @dragover.prevent="
          dragging.length && destination($event, cards.indexOf(c))
        "
        @drop.prevent="
          move(dragging, destination($event, cards.indexOf(c)), pile.id);
          endDrag();
        "
        @dragend="endDrag"
        :class="{
          before: marker?.index === cards.indexOf(c) && !marker.after,
          after: marker?.index === cards.indexOf(c) && marker.after,
        }"
        :aria-label="label(c) + ' dek ' + (1 + Math.floor(c / 54))"
        :aria-pressed="selection.includes(c)"
        @click="click(c, cards.indexOf(c))"
      >
        <Card
          :face="store.selected.find((m) => m[0] === c)?.[1] ?? c"
          :physical="c"
        />
      </button>
    </div>
  </div>
  <div
    v-if="store.game?.preparing && !arranging && hand.length"
    class="controls"
  >
    <button :disabled="store.busy" @click="store.send('hint')">
      ✧ {{ store.hintIndex ? "Petunjuk lain" : "Petunjuk" }}
    </button>
    <button
      v-if="store.hintIndex && selection.length && nextDeck"
      class="gold"
      :disabled="store.busy"
      @click="separate(nextDeck)"
    >
      + Dek baru
    </button>
    <button
      v-if="store.hintIndex"
      :disabled="store.busy"
      @click="store.cancelHint"
    >
      Matikan petunjuk
    </button>
  </div>
</template>
<style scoped>
.combined {
  color: var(--gold);
  font-size: 12px;
}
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
.hand {
  position: relative;
}
.edge {
  position: absolute;
  inset-block: 8px;
  width: 18px;
  display: grid;
  place-items: center;
  background: #f3cc8326;
  color: var(--gold);
  border: 1px dashed var(--gold);
  border-radius: 8px;
  pointer-events: none;
}
.edge.left {
  left: 0;
}
.edge.right {
  right: 0;
}
.edge-buttons button {
  color: var(--gold);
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
