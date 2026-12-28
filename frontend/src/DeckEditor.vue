<script setup lang="ts">
import DiscardedCards from "./DiscardedCards.vue";
import { label } from "./cards";
import { toRefs } from "vue";
import type { GameSetup } from "./useGameSetup";
type DeckSetup = Pick<
  GameSetup,
  "count" | "rest" | "manualDiscards" | "excluded"
> & {
  rules: Pick<GameSetup["rules"], "auto" | "random_discard" | "decks">;
};
const props = defineProps<{ setup: DeckSetup }>();
const { count, rest, rules, manualDiscards, excluded } = toRefs(props.setup);
function toggle(card: number) {
  excluded.value = excluded.value.includes(card)
    ? excluded.value.filter((c) => c !== card)
    : [...excluded.value, card];
}
</script>

<template>
  <p>{{ count }} aktif · {{ rest }} sisa</p>
  <label
    ><input type="checkbox" v-model="rules.auto" /> Buang sisa otomatis</label
  >
  <label v-if="rules.auto"
    >Cara membuang sisa
    <select v-model="rules.random_discard">
      <option :value="false">Buang kartu tertinggi</option>
      <option :value="true">Buang kartu acak</option>
    </select>
  </label>
  <p v-if="rules.auto && rules.random_discard">
    Server memilih {{ rest }} kartu secara acak sebelum membagikan kartu. Jika
    pembuka ditentukan oleh kartu 3, minimal satu kartu 3 tetap dimainkan.
  </p>
  <p v-else-if="rules.auto">
    Joker dibuang lebih dulu, lalu 2♠, 2♥, 2♣, 2♦ dan seterusnya.
  </p>
  <p>Ketuk kartu untuk mengeluarkannya. Ketuk lagi untuk mengembalikan.</p>
  <DiscardedCards title="Dibuang manual" :cards="manualDiscards" />
  <button @click="excluded = []">Aktifkan semua</button>
  <div v-for="d in rules.decks" :key="d">
    <h3>Dek {{ d }}</h3>
    <div class="deck">
      <button
        v-for="n in 54"
        :key="n"
        :aria-pressed="excluded.includes((d - 1) * 54 + n - 1)"
        :class="{ red: n % 2 === 1 }"
        @click="toggle((d - 1) * 54 + n - 1)"
      >
        {{ n > 52 ? (n === 53 ? "JK merah" : "JK hitam") : label(n - 1) }}
      </button>
    </div>
  </div>
</template>
