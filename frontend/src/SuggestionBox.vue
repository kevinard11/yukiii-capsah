<script setup lang="ts">
import { ref, nextTick } from "vue";
defineProps<{ playing: boolean; ready: boolean }>();
type Scope = "mine" | "open" | "favorites" | "done";
type Item = {
  id: number;
  message: string;
  nickname: string | null;
  created_at: string;
  completed: boolean;
  favorite: boolean;
};
const tabs: Record<Scope, string> = {
  mine: "Saran saya",
  open: "Masuk",
  favorites: "Favorit",
  done: "Selesai",
};
const visible = ref(false);
const dialog = ref<HTMLDialogElement>();
const scope = ref<Scope>("mine");
const items = ref<Item[]>([]);
const admin = ref(false),
  guest = ref(false),
  busy = ref(false),
  more = ref(false);
const draft = ref(""),
  notice = ref(""),
  error = ref("");
const removing = ref<number>();
const date = new Intl.DateTimeFormat("id-ID", {
  dateStyle: "medium",
  timeStyle: "short",
});
async function request(action = "list", id?: number, append = false) {
  if (busy.value) return;
  busy.value = true;
  error.value = notice.value = "";
  removing.value = undefined;
  try {
    const r = await fetch("/api/capsah-banting/suggestions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action,
        scope: scope.value,
        id,
        message: action === "send" ? draft.value.trim() : undefined,
        before: append ? items.value.at(-1)?.id : undefined,
      }),
    });
    const data = await r.json();
    if (!r.ok)
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Saran tidak dapat diproses.",
      );
    admin.value = data.admin;
    guest.value = data.guest;
    items.value = append ? [...items.value, ...data.items] : data.items;
    more.value = data.more;
    if (action === "send") {
      draft.value = "";
      notice.value = "Terima kasih! Saranmu sudah terkirim.";
    }
    if (action === "complete") notice.value = "Saran dipindahkan ke Selesai.";
    if (action === "delete") notice.value = "Saran dihapus dari daftar.";
  } catch (e) {
    error.value =
      e instanceof Error &&
      !(e instanceof TypeError || e instanceof SyntaxError)
        ? e.message
        : "Gagal menghubungi layanan saran. Coba lagi.";
  } finally {
    busy.value = false;
  }
}
function select(next: Scope) {
  scope.value = next;
  items.value = [];
  more.value = false;
  request();
}
async function open() {
  visible.value = true;
  await nextTick();
  admin.value = guest.value = false;
  dialog.value?.showModal();
  select("mine");
}
</script>
<template>
  <button
    type="button"
    :disabled="!ready || busy"
    @click="open"
    aria-haspopup="dialog"
  >
    Saran
  </button>
  <Teleport to="body">
    <dialog
      v-if="visible"
      ref="dialog"
      class="suggestions"
      aria-labelledby="suggestion-title"
      @close="
        draft = '';
        visible = false;
        items = [];
      "
    >
      <div class="row">
        <div>
          <small class="eyebrow">CAPSAH</small>
          <h2 id="suggestion-title">Kotak saran</h2>
        </div>
        <button type="button" aria-label="Tutup saran" @click="dialog?.close()">
          ✕
        </button>
      </div>
      <small v-if="playing"
        >Permainan tetap berjalan selama panel ini terbuka.</small
      >
      <div class="filters" v-if="admin">
        <button
          v-for="(label, key) in tabs"
          :key="key"
          :aria-pressed="scope === key"
          :disabled="busy"
          @click="select(key)"
        >
          {{ label }}
        </button>
      </div>
      <form v-if="scope === 'mine'" @submit.prevent="request('send')">
        <label for="suggestion-text"
          >Apa yang ingin kamu perbaiki di Capsah?</label
        >
        <textarea
          id="suggestion-text"
          required
          v-model="draft"
          rows="3"
          maxlength="1000"
          :disabled="busy"
          placeholder="Contoh: Tambahkan pilihan warna meja…"
        ></textarea>
        <div class="row">
          <small>{{ draft.length }} / 1.000</small
          ><button class="gold" :disabled="busy || !draft.trim()">
            Kirim saran
          </button>
        </div>
        <small v-if="guest"
          >Riwayat tamu hanya tersedia selama cookie di browser ini masih ada.
          Saat login, riwayat akun ditampilkan terpisah.</small
        >
      </form>
      <p v-if="notice" role="status">{{ notice }}</p>
      <div v-if="error" role="alert">
        {{ error }}
        <button :disabled="busy" @click="select(scope)">Coba lagi</button>
      </div>
      <h3>{{ tabs[scope] }}</h3>
      <small v-if="!items.length && !error">{{
        busy ? "Memuat…" : "Belum ada saran di sini."
      }}</small>
      <article v-for="item in items" :key="item.id">
        <div class="row">
          <strong>{{
            item.nickname || (item.completed ? "✓ Selesai" : "Terkirim")
          }}</strong><small>{{ date.format(new Date(item.created_at)) }}</small>
        </div>
        <p>{{ item.message }}</p>
        <div
          class="filters"
          v-if="admin && scope !== 'mine' && !item.completed"
        >
          <template v-if="removing === item.id">
            <span>Hapus dari daftar?</span>
            <button @click="removing = undefined">Batal</button>
            <button
              class="remove"
              :disabled="busy"
              @click="request('delete', item.id)"
            >
              Ya, hapus
            </button>
          </template>
          <template v-else>
            <button
              :aria-pressed="item.favorite"
              :disabled="busy"
              @click="request(item.favorite ? 'unstar' : 'star', item.id)"
            >
              {{ item.favorite ? "★" : "☆" }} Favorit
            </button>
            <button :disabled="busy" @click="request('complete', item.id)">
              ✓ Selesai
            </button>
            <button class="remove" :disabled="busy" @click="removing = item.id">
              Hapus
            </button>
          </template>
        </div>
      </article>
      <button
        v-if="more"
        :disabled="busy"
        @click="request('list', undefined, true)"
      >
        Lihat lebih banyak
      </button>
    </dialog>
  </Teleport>
</template>
<style scoped>
.suggestions {
  width: min(94vw, 540px);
  max-height: 90dvh;
  padding: clamp(16px, 4vw, 26px);
  border-radius: 20px;
  color: #faf6e9;
  border: 1px solid var(--line);
  background: linear-gradient(145deg, #15493c, #082822);
  overscroll-behavior: contain;
  box-shadow: 0 24px 80px #001b16aa;
}
.suggestions::backdrop {
  background: #021410bc;
  backdrop-filter: blur(4px);
}
h2,
h3 {
  font-family: Georgia, serif;
  margin: 0;
}
h3,
form,
article,
.filters,
[role="alert"] {
  margin-top: 1rem;
}
textarea {
  display: block;
  width: 100%;
  resize: vertical;
  font: inherit;
  background: #04241f;
  color: inherit;
  border: 1px solid var(--line);
  border-radius: 10px;
  padding: 0.75rem;
  margin: 0.6rem 0;
}
textarea::placeholder,
small:not(.eyebrow) {
  color: #c0d9d0;
}
form small:last-child {
  margin-top: 0.5rem;
}
article {
  padding: 14px;
  background: #031c194d;
  border: 1px solid var(--line);
  border-radius: 12px;
}
article p {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  margin: 0.6rem 0 0;
}
.filters {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  align-items: center;
}
.filters button {
  padding: 0.5rem 0.65rem;
  font-size: 0.83rem;
}
[aria-pressed="true"],
strong,
[role="status"] {
  color: var(--gold);
}
[aria-pressed="true"] {
  border-color: var(--gold);
}
.remove,
[role="alert"] {
  color: #ffbfb4;
}
@media (max-width: 470px) {
  :global(header:has(nav button[aria-haspopup="dialog"]) .brand small) {
    display: none;
  }
  :global(header:has(nav button[aria-haspopup="dialog"]) nav) {
    flex-wrap: wrap;
    justify-content: flex-end;
  }
}
</style>
