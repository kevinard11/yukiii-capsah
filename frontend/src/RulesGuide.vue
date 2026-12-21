<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { chapters } from "./rules";
defineProps<{ playing: boolean }>();
defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>();
const reader = ref<HTMLElement>();
const current = ref(0);
const search = ref("");
const query = computed(() => search.value.trim().toLowerCase());
const matches = computed(() =>
  chapters.flatMap((chapter, index) => {
    const whole = chapter.title.toLowerCase().includes(query.value);
    const overview = chapter.intro.toLowerCase().includes(query.value);
    const topics = chapter.topics.filter(
      (t) =>
        whole ||
        [t.title, t.text, t.cards]
          .join(" ")
          .toLowerCase()
          .includes(query.value),
    );
    return topics.length || overview
      ? [{ chapter, index, topics, overview }]
      : [];
  }),
);
function select(index: number) {
  current.value = index;
  search.value = "";
  reader.value?.focus();
}
watch([current, query], () => reader.value?.scrollTo(0, 0), { flush: "post" });
onMounted(() => dialog.value?.showModal());
</script>
<template>
  <dialog
    ref="dialog"
    aria-labelledby="rules-title"
    @cancel.prevent="$emit('close')"
    @click.self="$emit('close')"
  >
    <div class="guide">
      <div class="bar">
        <div>
          <h2 id="rules-title">
            <span aria-hidden="true">♠</span> Aturan Capsah
          </h2>
          <small v-if="playing">Waktu permainan tetap berjalan.</small>
        </div>
        <button
          class="close"
          aria-label="Tutup"
          autofocus
          @click="$emit('close')"
        >
          ✕
        </button>
      </div>
      <div class="menu">
        <input
          v-model="search"
          type="search"
          aria-label="Cari aturan"
          placeholder="Cari aturan…"
        />
        <select
          aria-label="Pilih bab"
          :value="current"
          @change="select(Number(($event.target as HTMLSelectElement).value))"
        >
          <option v-for="(c, i) in chapters" :key="c.title" :value="i">
            {{ i + 1 }}. {{ c.title }}
          </option>
        </select>
        <div class="contents" role="navigation" aria-label="Daftar bab">
          <button
            v-for="(c, i) in chapters"
            :key="c.title"
            :aria-current="!query && current === i ? 'page' : undefined"
            @click="select(i)"
          >
            <span>{{ String(i + 1).padStart(2, "0") }}</span>{{ c.title }}
          </button>
        </div>
      </div>
      <div ref="reader" class="reader" tabindex="0" aria-label="Isi aturan">
        <template v-if="query">
          <div class="kicker" role="status">
            {{ matches.length }} bab ditemukan
          </div>
          <p v-if="!matches.length">
            Coba kata lain, misalnya “BOM”, “lewat”, atau “Joker”.
          </p>
          <button class="reset" @click="search = ''">Hapus pencarian</button>
        </template>
        <article
          v-for="{ chapter, index, topics, overview } in query
            ? matches
            : matches.filter((m) => m.index === current)"
          :key="chapter.title"
        >
          <div v-if="!query" class="kicker">
            Bab {{ index + 1 }} dari {{ chapters.length }}
          </div>
          <h3>{{ chapter.title }}</h3>
          <p v-if="overview" class="intro-text">{{ chapter.intro }}</p>
          <section v-for="topic in topics" :key="topic.title">
            <h4>{{ topic.title }}</h4>
            <div v-if="topic.cards" class="examples">
              <span
                v-for="(card, i) in topic.cards.split(' ')"
                :key="i"
                :class="{ ruby: /[♦♥]/.test(card), arrow: card === '→' }"
                >{{ card }}</span
              >
            </div>
            <p>{{ topic.text }}</p>
          </section>
          <button v-if="query" class="reset" @click="select(index)">
            Baca bab lengkap →
          </button>
        </article>
      </div>
      <div class="pager" v-if="!query">
        <button :disabled="current === 0" @click="select(current - 1)">
          ← Sebelumnya
        </button>
        <button
          v-if="current < chapters.length - 1"
          class="gold"
          @click="select(current + 1)"
        >
          Berikutnya →
        </button>
        <button v-else class="gold" @click="$emit('close')">Selesai ✓</button>
      </div>
    </div>
  </dialog>
</template>
<style scoped>
:global(body:has(dialog[open])) {
  overflow: hidden;
}
dialog {
  width: min(960px, 96vw);
  height: min(780px, 94dvh);
  max-height: 96dvh;
  max-width: 96vw;
  border: 1px solid #d9c58a55;
  border-radius: 22px;
  padding: 0;
  background: #0b302a;
  color: #fff9eb;
  overflow: hidden;
  box-shadow: 0 22px 90px #001410aa;
  color-scheme: dark;
}
dialog::backdrop {
  background: #001711d9;
}
.guide {
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr);
  grid-template-rows: auto minmax(0, 1fr) auto;
  height: 100%;
}
.bar,
.pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 16px 26px;
}
.bar {
  grid-column: 1/-1;
  background: linear-gradient(120deg, #185044, #0b302a);
  border-bottom: 1px solid var(--line);
}
.bar span,
small,
.kicker,
.reset {
  color: var(--gold);
}
h2 {
  font-size: 28px;
}
.close {
  width: 42px;
  height: 42px;
  padding: 0;
}
.menu {
  grid-row: 2/4;
  overflow: auto;
  padding: 18px 12px;
  background: #072620;
}
input::placeholder {
  color: #aec5b9;
}
input {
  width: 100%;
  height: 42px;
  cursor: text;
}
select {
  display: none;
}
.contents {
  display: grid;
  gap: 3px;
  margin-top: 14px;
}
.contents button {
  display: flex;
  align-items: center;
  gap: 12px;
  background: none;
  border-color: transparent;
  text-align: left;
  padding: 10px 9px;
  font-weight: 500;
}
.contents span {
  font-size: 12px;
  color: #b1cbbf;
  font-variant-numeric: tabular-nums;
}
.contents button:hover {
  background: #ffffff0d;
}
.contents button[aria-current] {
  box-shadow: inset 3px 0 var(--gold);
  color: #ffe3a1;
  background: #f3cc8317;
  border-color: #f3cc8344;
}
.reader {
  overflow: auto;
  overscroll-behavior: contain;
  padding: clamp(18px, 3vw, 36px);
  outline-offset: -3px;
}
article + article {
  margin-top: 30px;
}
.kicker {
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 2px;
  font-weight: 700;
}
h3 {
  font:
    normal clamp(28px, 4vw, 40px)/1.1 Georgia,
    serif;
  margin: 8px 0 12px;
}
p {
  line-height: 1.65;
  color: #d7e8df;
  font-size: 16px;
}
.intro-text {
  font-size: 17px;
  color: #fff0cc;
}
section {
  border-top: 1px solid var(--line);
  margin-top: 20px;
  padding-top: 18px;
}
h4 {
  margin: 0 0 6px;
  color: var(--gold);
  font-size: 18px;
}
.examples {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin: 12px 0;
}
.examples span {
  display: grid;
  place-items: center;
  min-width: 35px;
  height: 47px;
  padding: 3px 5px;
  background: #fff9e9;
  color: #122724;
  font:
    bold 18px Georgia,
    serif;
  border-radius: 6px;
  box-shadow: 0 3px 0 #abac9f;
}
.examples .ruby {
  color: #b32735;
}
.examples .arrow {
  background: none;
  color: var(--gold);
  box-shadow: none;
  min-width: 16px;
}
.reset {
  margin-top: 12px;
}
.pager {
  border-top: 1px solid var(--line);
}
@media (max-width: 720px) {
  .guide {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto auto minmax(0, 1fr) auto;
  }
  .bar,
  .pager {
    padding: 10px 14px;
  }
  h2 {
    font-size: 23px;
  }
  .menu {
    grid-row: 2;
    display: grid;
    grid-template-columns: 1fr 1.3fr;
    gap: 8px;
    padding: 10px;
  }
  .contents {
    display: none;
  }
  select {
    display: block;
  }
  input,
  select,
  .pager button {
    font-size: 14px;
    padding: 10px 7px;
  }
  .examples span {
    min-width: 30px;
    height: 41px;
    font-size: 16px;
  }
}
</style>
