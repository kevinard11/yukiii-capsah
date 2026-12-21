<script setup lang="ts">
import { ref, watch, computed } from "vue";
import { useTable } from "./store";
const selected = defineModel<string>({ required: true });
const store = useTable();
const title = ref(""),
  code = ref(""),
  deleting = ref("");
const clubs = computed(() => store.profile?.clubs ?? []);
watch(clubs, (list) => {
  if (!list.some((c) => c.joined && c.code === selected.value))
    selected.value = "";
});
async function submit(action: string, club = "", ticket = "") {
  await store.send("club_" + action, { club, ticket, title: title.value });
  if (store.error) return;
  if (action === "create") title.value = "";
  if (action === "request") code.value = "";
  deleting.value = "";
}
</script>
<template>
  <details class="clubs">
    <summary>Grup saya · {{ clubs.length }}</summary>
    <form @submit.prevent="submit('create')">
      <input
        aria-label="Nama grup"
        v-model.trim="title"
        placeholder="Nama grup"
        maxlength="40"
        required
      /><button :disabled="store.busy">Buat grup</button>
    </form>
    <form @submit.prevent="submit('request', code.toUpperCase())">
      <input
        aria-label="Kode grup"
        v-model.trim="code"
        placeholder="Kode grup"
        maxlength="12"
        required
      /><button :disabled="store.busy">Minta masuk</button>
    </form>
    <button @click="store.send('list')" :disabled="store.busy">
      Perbarui daftar
    </button>
    <article v-for="club in clubs" :key="club.code">
      <strong>{{ club.title }}</strong>
      <p v-if="!club.joined">Menunggu persetujuan pemilik</p>
      <template v-else>
        <p>
          Kode grup <code>{{ club.code }}</code>
        </p>
        <div class="row" v-for="(m, i) in club.members" :key="i">
          <span>{{ m.name }}</span
          ><b>{{ m.score }} poin</b>
        </div>
        <template v-if="club.owner">
          <div v-for="r in club.requests" :key="r.ticket" class="row">
            <span>{{ r.name }}</span>
            <button
              :disabled="store.busy"
              @click="submit('approve', club.code, r.ticket)"
            >
              Terima
            </button>
            <button
              :disabled="store.busy"
              @click="submit('reject', club.code, r.ticket)"
            >
              Tolak
            </button>
          </div>
          <button v-if="deleting !== club.code" @click="deleting = club.code">
            Hapus grup
          </button>
          <template v-else>
            <p>Hapus grup dan seluruh poin anggotanya secara permanen?</p>
            <button :disabled="store.busy" @click="submit('delete', club.code)">
              Ya, hapus
            </button>
            <button @click="deleting = ''">Batal</button>
          </template>
        </template>
      </template>
    </article>
    <small>Juara 1 +4 · Juara 2 +2 · Juara lain 0 · Pecundang −1</small>
  </details>
  <label
    >Ruang baru
    <select v-model="selected">
      <option value="">Tanpa grup</option>
      <option
        v-for="club in clubs.filter((c) => c.joined)"
        :key="club.code"
        :value="club.code"
      >
        {{ club.title }} · khusus anggota
      </option>
    </select></label
  >
</template>
<style scoped>
form {
  display: flex;
  gap: 6px;
  margin: 8px 0;
}
input {
  flex: 1;
}
article {
  border-top: 1px solid var(--line);
  padding: 10px 0;
  overflow-wrap: anywhere;
}
strong,
b,
code {
  color: var(--gold);
}
button {
  padding: 6px 10px;
  margin: 4px 0;
}
select {
  max-width: 100%;
}
</style>
