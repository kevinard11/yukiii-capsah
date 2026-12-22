<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from "vue";
import { useTable } from "./store";
const store = useTable();
const emit = defineEmits<{ create: [club: { code: string; title: string }] }>();
const stale = ref(false);
let timer: number | undefined;
async function refresh() {
  const ok = await store.refreshClubs();
  if (ok !== undefined) stale.value = !ok;
}
// Anggota dapat melihat ruang baru tanpa membuka panel pengelolaan grup.
const managing = ref(false);
onMounted(() => {
  refresh();
  timer = window.setInterval(() => {
    if (clubs.value.length || managing.value) refresh();
  }, 5000);
});
onUnmounted(() => clearInterval(timer));
async function join(code: string) {
  await store.send("join", { code });
  if (store.error) await refresh();
}
const title = ref(""),
  code = ref(""),
  deleting = ref("");
const clubs = computed(() => store.profile?.clubs ?? []);
const recent = computed(
  () => store.profile?.games.filter((item) => item.clubTitle) ?? [],
);
async function submit(action: string, club = "", ticket = "") {
  await store.send("club_" + action, { club, ticket, title: title.value });
  if (store.error) return;
  if (action === "create") title.value = "";
  if (action === "request") code.value = "";
  deleting.value = "";
}
</script>
<template>
  <section class="clubs" aria-label="Grup saya">
    <div class="row heading">
      <div>
        <div class="eyebrow">CAPSAH &nbsp; / &nbsp; GRUP</div>
        <h1>Grup saya</h1>
      </div>
      <button @click="refresh" :disabled="store.busy">Perbarui daftar</button>
    </div>
    <p v-if="stale" role="status">
      Daftar ruang belum berhasil diperbarui. Mencoba lagi…
    </p>
    <div class="club-layout">
      <div>
        <article v-if="!clubs.length" class="empty-clubs">
          <strong>Belum ada grup</strong>
          <p>Buat grup pertama atau masukkan kode grup dari teman.</p>
        </article>
        <article v-for="club in clubs" :key="club.code">
          <div class="row">
            <div>
              <strong>{{ club.title }}</strong>
              <small
                >Kode grup <code>{{ club.code }}</code></small
              >
            </div>
            <button
              class="gold"
              v-if="club.joined"
              :disabled="store.busy"
              @click="emit('create', { code: club.code, title: club.title })"
            >
              Buat ruang
            </button>
          </div>
          <p v-if="!club.joined">Menunggu persetujuan pemilik</p>
          <template v-else>
            <small v-if="!club.rooms.length"
              >Belum ada ruang dengan kursi kosong.</small
            >
            <div v-for="room in club.rooms" :key="room.code" class="row room">
              <div>
                <b>Meja {{ room.host }}</b>
                <small v-if="room.openingName"
                  >Pembuka · {{ room.openingName }}</small
                >
                <small
                  >Ruang <code>{{ room.code }}</code></small
                >
                <small
                  >{{ room.occupied }}/{{ room.capacity }} pemain ·
                  {{ room.capacity - room.occupied }} kursi kosong</small
                >
              </div>
              <button
                class="gold"
                :disabled="store.busy || room.reserved"
                @click="join(room.code)"
              >
                {{
                  room.seated
                    ? "Kembali ke ruang"
                    : room.reserved
                      ? "Kursi dicadangkan"
                      : "Gabung"
                }}
              </button>
            </div>
            <details open>
              <summary>
                Peringkat grup · {{ club.members.length }} anggota
              </summary>
              <div class="row" v-for="(m, i) in club.members" :key="i">
                <span>{{ m.name }}</span><b>{{ m.score }} poin</b>
              </div>
            </details>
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
              <button
                v-if="deleting !== club.code"
                @click="deleting = club.code"
              >
                Hapus grup
              </button>
              <template v-else>
                <p>Hapus grup dan seluruh poin anggotanya secara permanen?</p>
                <button
                  :disabled="store.busy"
                  @click="submit('delete', club.code)"
                >
                  Ya, hapus
                </button>
                <button @click="deleting = ''">Batal</button>
              </template>
            </template>
          </template>
        </article>
      </div>
      <div class="club-tools">
        <article>
          <details
            :open="!clubs.length"
            @toggle="managing = ($event.target as HTMLDetailsElement).open"
          >
            <summary>Buat grup atau minta masuk</summary>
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
          </details>
        </article>
        <article v-if="recent.length">
          <details>
            <summary>Permainan grup terakhir</summary>
            <button
              v-for="item in recent"
              :key="item.code"
              class="full"
              :disabled="store.busy"
              @click="store.send('read', { code: item.code })"
            >
              {{ item.clubTitle }} · {{ item.names.join(" · ") }} —
              {{ item.result || (item.done ? "Hasil" : "Lanjut") }}
            </button>
          </details>
        </article>
        <article>
          <strong>Skor grup</strong>
          <p>Juara 1 +4 · Juara 2 +2<br />Juara lainnya 0 · Pecundang −1</p>
        </article>
      </div>
    </div>
  </section>
</template>
<style scoped>
.clubs {
  max-width: 980px;
  margin: 32px auto;
}
.heading {
  margin-bottom: 24px;
}
h1 {
  font:
    italic clamp(30px, 5vw, 54px)/1.2 Georgia,
    serif;
  color: var(--gold);
  letter-spacing: -1px;
  margin: 6px 0 0;
}
.club-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(300px, 1fr);
  gap: 20px;
}
.club-layout > div {
  min-width: 0;
}
.clubs article {
  background: linear-gradient(135deg, #154838, #0b302a);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 18px;
  margin-bottom: 14px;
  overflow-wrap: anywhere;
}
.clubs article strong {
  font:
    bold 21px Georgia,
    serif;
}
.clubs article > details {
  margin: 12px 0;
}
@media (max-width: 760px) {
  .club-layout {
    grid-template-columns: minmax(0, 1fr);
    gap: 0;
  }
  .heading .eyebrow {
    letter-spacing: 1px;
  }
  .clubs article {
    padding: 14px;
  }
}
.clubs summary {
  margin: 8px 0;
}
.clubs small {
  display: block;
}
.row > div {
  min-width: 0;
}
.row button {
  flex-shrink: 0;
}
.room {
  background: #ffffff0c;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 8px 12px;
  margin: 8px 0;
}

form {
  display: flex;
  gap: 6px;
  margin: 8px 0;
}
input {
  flex: 1;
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
</style>
