<script setup lang="ts">
import SuggestionBox from "./SuggestionBox.vue";
import RulesGuide from "./RulesGuide.vue";
import ClubPanel from "./ClubPanel.vue";
import SeatChat from "./SeatChat.vue";
import TableChat from "./TableChat.vue";
import DiscardedCards from "./DiscardedCards.vue";
import { computed, ref, watch, reactive, onMounted, onUnmounted } from "vue";
import { storeToRefs } from "pinia";
import { useTable, type Event as PlayEvent } from "./store";
import RoundHistory from "./RoundHistory.vue";
import PlayerHand from "./PlayerHand.vue";
import Card from "./PlayingCard.vue";
import { isJoker, suits, ranks, label } from "./cards";
const store = useTable();
const { game: g, profile, busy, error, selected } = storeToRefs(store);
const { send, home } = store;
const groupRoute = ref(location.hash === "#grup");
const inGroups = computed(
  () => groupRoute.value && profile.value && !profile.value.guest,
);
const creating = ref<{ code: string; title: string }>();
const firstMember = ref("");
const groupMembers = computed(
  () =>
    profile.value?.clubs.find((c) => c.code === creating.value?.code)
      ?.members ?? [],
);
const recent = computed(
  () => profile.value?.games.filter((item) => !item.clubTitle) ?? [],
);
function openGroups() {
  location.hash = "grup";
}
function syncRoute() {
  groupRoute.value = location.hash === "#grup";
  creating.value = undefined;
  panel.value = "";
  if (g.value && !groupRoute.value) home();
  window.scrollTo(0, 0);
}
onMounted(() => window.addEventListener("hashchange", syncRoute));
onUnmounted(() => window.removeEventListener("hashchange", syncRoute));
function back() {
  if (g.value) home();
  else if (creating.value) creating.value = undefined;
  else location.hash = "";
  window.scrollTo(0, 0);
}
function configureGroup(group: { code: string; title: string }) {
  firstMember.value = "";
  creating.value = group;
  window.scrollTo(0, 0);
}
const hidden = ref(false);
watch(
  () => g.value?.code,
  () => {
    hidden.value = false;
    if (g.value) creating.value = undefined;
  },
);
watch(
  () => g.value?.vote?.until,
  () => {
    panel.value = "";
  },
);
watch(
  () => g.value?.removed,
  (removed) => {
    if (removed) panel.value = "";
  },
);
const opponent = ref<number>();
watch(
  () => [g.value?.me, g.value?.code, g.value?.done] as const,
  (next, prev) => {
    if (next.some((v, i) => v !== prev[i])) opponent.value = undefined;
  },
);
const fullscreen = ref(false);
function syncScreen() {
  fullscreen.value = !!document.fullscreenElement;
}
onMounted(() => document.addEventListener("fullscreenchange", syncScreen));
onUnmounted(() => document.removeEventListener("fullscreenchange", syncScreen));
async function toggleScreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    error.value = "Layar penuh tidak tersedia di browser ini.";
  }
}
const seats = ref<number[]>([]);
function swap(i: number) {
  const order = seats.value;
  [order[i], order[i - 1]] = [order[i - 1], order[i]];
}
const rules = reactive({
  players: 4,
  decks: 1,
  first: -1,
  left: false,
  shuffle: false,
  bomb: true,
  royal_bomb: false,
  waris: false,
  offer_mode: "auto",
  no_two: true,
  seconds: 0,
  timeout_action: "skip",
  level: "medium",
  auto: true,
  random_discard: false,
});
const excluded = ref<number[]>([]),
  panel = ref(""),
  code = ref(""),
  joker = ref(-1),
  face = ref(0),
  now = ref(Date.now());
const seen = ref(0);
const latestMessage = computed(() => g.value?.chat?.at(-1));
watch([panel, latestMessage], ([open, last]) => {
  if (open === "Obrolan" || !last) seen.value = last?.time ?? 0;
});
const signs = ["Batu", "Gunting", "Kertas"];
const manualDiscards = computed(() =>
  excluded.value.filter((c) => c < 54 * rules.decks),
);
const count = computed(() => 54 * rules.decks - manualDiscards.value.length);
const rest = computed(() => count.value % rules.players);
const hasThree = computed(() =>
  Array.from({ length: rules.decks }, (_, d) => d * 54).some((c) =>
    [0, 1, 2, 3].some((i) => !excluded.value.includes(c + i)),
  ),
);
const automaticOpening = computed(() =>
  creating.value ? !firstMember.value : rules.first === -1,
);
const valid = computed(
  () =>
    (hasThree.value || !automaticOpening.value) &&
    count.value >= rules.players &&
    (rules.auto || !rest.value) &&
    (!!creating.value || rules.first < rules.players),
);
const myTurn = computed(
  () =>
    g.value?.me === g.value?.turn &&
    !g.value?.done &&
    !g.value?.preparing &&
    !busy.value,
);
const localNames = ref(Array.from({ length: 10 }, () => ""));
const names = computed(() =>
  localNames.value.slice(0, rules.players).map((n) => n.trim()),
);
const named = computed(
  () =>
    names.value.every(Boolean) &&
    new Set(names.value.map((n) => n.toLowerCase())).size === rules.players,
);
const voter = ref<number>();
const opened = ref(-1);
const covered = computed(() => {
  const game = g.value;
  if (!game?.local || game.done) return false;
  // Pemenang WARIS sudah tidak punya kartu, tetapi perlu menerima perangkat.
  if (game.waris?.length || game.duel?.length)
    return opened.value !== game.version;
  return !game.hand.length;
});
const flight = ref<PlayEvent>();
let flightTimer: number;
watch(
  () => g.value?.version,
  () => {
    opened.value = -1;
    voter.value = undefined;
    if (panel.value === "Joker" && !g.value?.hand.includes(joker.value)) {
      pendingJokers = [];
      panel.value = "";
    }
  },
);
watch(
  () => g.value?.history?.length,
  (v, old) => {
    const event = g.value?.history?.at(-1);
    if (old !== undefined && v !== old && event?.moves.length) {
      flight.value = event;
      clearTimeout(flightTimer);
      flightTimer = window.setTimeout(() => (flight.value = undefined), 650);
    }
  },
);
async function reveal() {
  const version = g.value?.version;
  await send("open", { target: voter.value });
  if (version !== undefined && version === g.value?.version && !error.value)
    opened.value = version;
}
function position(p: number) {
  const game = g.value!;
  const angle =
    (2 *
      Math.PI *
      (game.order.indexOf(p) - game.order.indexOf(game.local ? 0 : game.me))) /
    game.order.length;
  const x = -Math.sin(angle) * 40,
    y = Math.cos(angle) * 41;
  return {
    left: 50 + x + "%",
    top: `max(min(46px, 17cqh), ${50 + y}%)`,
    "--offset": -x + "cqw",
    "--dx": x + "cqw",
    "--dy": y + "cqh",
  };
}
// Urutkan nomor kursi untuk hasil saja. Posisi pemain di meja tetap sama.
const standings = computed(() => {
  const game = g.value;
  if (!game?.done) return [];
  const victims = game.bombVictims ?? [];
  const remaining = game.names
    .map((_, p) => p)
    .filter((p) => !game.finish.includes(p) && !victims.includes(p));
  return [...game.finish, ...remaining, ...victims];
});
function place(p: number) {
  const game = g.value!;
  const victims = game.bombVictims ?? [];
  if (victims.includes(p))
    return (
      "#" +
      (game.names.length - victims.length + victims.indexOf(p) + 1) +
      " · " +
      game.results[p]
    );
  if (game.done && !game.finish.includes(p)) {
    const status =
      victims.length && game.results[p] === "Pecundang"
        ? "Charity"
        : game.results[p];
    return (
      "#" + (standings.value.indexOf(p) + 1) + (status ? " · " + status : "")
    );
  }
  const i = game.finish.indexOf(p);
  return i < 0
    ? game.results[p]
    : "#" + (i + 1) + (game.results[p]?.includes("BOM") ? " · BOM" : "");
}
function move(c: number) {
  return selected.value.find((m) => m[0] === c);
}
let pendingJokers: number[] = [];
function useCards(cards: number[]) {
  store.cancelHint();
  selected.value = cards
    .filter((id) => !isJoker(id))
    .map((id) => [id, id % 54]);
  pendingJokers = cards.filter(isJoker);
  nextJoker();
}
function nextJoker() {
  const id = pendingJokers.shift();
  if (id === undefined) {
    panel.value = "";
    return;
  }
  joker.value = id;
  face.value = 0;
  panel.value = "Joker";
}
function choose(c: number) {
  if (g.value?.offer) {
    if (!myTurn.value || g.value.offer.card) return;
    if (move(c)) {
      selected.value = [];
      return;
    }
    selected.value = [];
    if (g.value.offerMode === "show") {
      selected.value = [[c, c % 54]];
      return;
    }
  }
  if (move(c)) selected.value = selected.value.filter((m) => m[0] !== c);
  else if (selected.value.length < 5) {
    if (isJoker(c)) {
      pendingJokers = [c];
      nextJoker();
    } else selected.value.push([c, c % 54]);
  }
}
function start(action: string) {
  send(action, {
    first_member: action === "room" && creating.value ? firstMember.value : "",
    club: action === "room" ? (creating.value?.code ?? "") : "",
    names: action === "local" ? names.value : [],
    rules: {
      ...rules,
      first: creating.value ? -1 : rules.first,
      seats: seats.value,
      excluded: manualDiscards.value,
    },
  });
}
const clock = window.setInterval(() => (now.value = Date.now()), 500);
onMounted(() => send("list"));
onUnmounted(() => clearInterval(clock));
</script>
<template>
  <header>
    <div class="brand">
      <span class="seal">♠</span>
      <div>Capsah<small>KEVINSIDE &nbsp; / &nbsp; CARD CLUB</small></div>
    </div>
    <nav>
      <button
        v-if="g?.owner && !g.done && !g.vote"
        @click="panel = 'Hentikan permainan'"
      >
        Stop
      </button>
      <SuggestionBox :playing="!!g && !g.done" :ready="!!profile" />
      <button @click="panel = 'Aturan'">ⓘ Aturan</button
      ><button v-if="g || inGroups" @click="back">
        ← {{ inGroups && (g || creating) ? "Grup" : "Lobi" }}</button
      ><span v-else class="user">{{
        profile?.guest ? "Tamu" : profile?.name
      }}</span>
    </nav>
  </header>
  <main>
    <ClubPanel v-if="!g && inGroups && !creating" @create="configureGroup" />
    <section v-else-if="!g" class="lobby">
      <div v-if="creating" class="intro group-intro">
        <div class="eyebrow">♣ &nbsp; RUANG GRUP</div>
        <h1>{{ creating.title }}</h1>
        <p>Hanya anggota grup ini yang bisa bergabung.</p>
      </div>
      <div v-else class="intro">
        <div class="eyebrow">◆ &nbsp; MEJA KLASIK &nbsp; ◆</div>
        <h1><i>Capsah</i></h1>
        <p>
          Susun kombinasi, baca langkah lawan,<br />dan habiskan kartumu lebih
          dulu.
        </p>
        <div class="fan" aria-hidden="true">
          <Card
            v-for="(f, i) in [31, 34, 37, 42, 47]"
            :key="i"
            :face="f"
            :style="{ '--tilt': (i - 2) * 13 + 'deg' }"
          />
        </div>
      </div>
      <div class="setup">
        <button
          v-if="!creating && profile && !profile.guest"
          class="group-link full"
          aria-label="Grup"
          @click="openGroups"
        >
          <span>♣ &nbsp; Grup</span><small>Ruang &amp; peringkat →</small>
        </button>
        <div class="row">
          <h2>Atur meja</h2>
          <button class="link" @click="panel = 'Editor dek'">Edit dek ↗</button>
        </div>
        <label>Jumlah pemain</label>
        <div class="tabs">
          <button
            v-for="n in 9"
            :key="n"
            :class="{ active: rules.players === n + 1 }"
            @click="
              rules.players = n + 1;
              rules.first = -1;
              seats = [];
            "
          >
            {{ n + 1 }}
          </button>
        </div>
        <div :class="{ pair: !creating }">
          <div>
            <label>Jumlah dek</label>
            <div class="tabs">
              <button
                v-for="n in 3"
                :key="n"
                :class="{ active: rules.decks === n }"
                @click="rules.decks = n"
              >
                {{ n }}
              </button>
            </div>
          </div>
          <div v-if="!creating">
            <label for="level">Level bot</label
            ><select id="level" v-model="rules.level">
              <option value="easy">Mudah</option>
              <option value="medium">Menengah</option>
              <option value="hard">Sulit</option>
              <option value="expert">Ahli</option>
            </select>
          </div>
        </div>
        <div class="pair">
          <div>
            <label for="dir">Arah giliran</label
            ><select id="dir" v-model="rules.left">
              <option :value="false">↻ Kanan</option>
              <option :value="true">↺ Kiri</option>
            </select>
          </div>
          <div>
            <label for="first">Pembuka</label
            ><select v-if="creating" id="first" v-model="firstMember">
              <option value="">3 tertinggi</option>
              <option
                v-for="member in groupMembers"
                :key="member.memberKey"
                :value="member.memberKey"
              >
                {{ member.name }}
              </option>
            </select>
            <select v-else id="first" v-model="rules.first">
              <option :value="-1">3 tertinggi</option>
              <option v-for="n in rules.players" :key="n" :value="n - 1">
                {{ n === 1 ? "Saya" : "Pemain " + n }}
              </option>
            </select>
          </div>
        </div>
        <label for="turn-timer">Timer giliran</label>
        <select id="turn-timer" v-model="rules.seconds">
          <option :value="0">Tanpa batas</option>
          <option v-for="n in [15, 30, 60]" :key="n" :value="n">
            {{ n }} detik
          </option>
        </select>
        <fieldset class="timeout-actions" :disabled="!rules.seconds">
          <legend>Saat waktu habis</legend>
          <label>
            <input
              type="radio"
              v-model="rules.timeout_action"
              value="skip"
              name="timeout-action"
            />
            Lewat
          </label>
          <label>
            <input
              type="radio"
              v-model="rules.timeout_action"
              value="auto"
              name="timeout-action"
            />
            Mainkan kartu otomatis
          </label>
        </fieldset>
        <small v-if="!rules.seconds" class="timer-help">
          Pilih 15, 30, atau 60 detik untuk mengaktifkan pilihan ini.
        </small>
        <label for="offer-mode">Jika penawaran disetujui</label>
        <select id="offer-mode" v-model="rules.offer_mode">
          <option value="auto">Buka otomatis dengan kartu tawaran</option>
          <option value="show">Tunjukkan saja · bebas memilih pembuka</option>
        </select>
        <label class="waris-option">
          <input type="checkbox" v-model="rules.waris" />
          <span
            ><strong>WARIS</strong
            ><small
              >Jika kartu terakhir tak terkalahkan, pilih pembuka putaran
              berikutnya.</small
            ></span
          >
        </label>
        <label class="waris-option">
          <input
            type="checkbox"
            v-model="rules.bomb"
            @change="rules.royal_bomb = false"
          />
          <span>
            <strong>BOM</strong>
            <small
              >Balas single 2 dengan empat kartu seangka bersimbol ♦ ♣ ♥
              ♠.</small
            >
          </span>
        </label>
        <label v-if="rules.bomb" class="waris-option royal-option">
          <input type="checkbox" v-model="rules.royal_bomb" />
          <span>
            <strong>BOM Royal Straight Flush</strong>
            <small>Izinkan juga 10–J–Q–K–A satu simbol sebagai BOM.</small>
          </span>
        </label>
        <details>
          <summary>Aturan tambahan</summary>
          <div class="checks">
            <label
              ><input type="checkbox" v-model="rules.shuffle" /> Kursi
              acak</label
            ><label
              ><input type="checkbox" v-model="rules.no_two" /> Larang tutup
              single 2</label
            >
          </div>
          <div v-if="!rules.shuffle">
            <button
              @click="
                seats = Array.from({ length: rules.players }, (_, i) => i)
              "
            >
              Atur urutan kursi
            </button>
            <div v-if="seats.length">
              <p>Klik untuk menggeser satu posisi ke kiri.</p>
              <button
                v-for="(seat, i) in seats"
                :key="seat"
                :disabled="!i"
                @click="swap(i)"
              >
                {{ seat === 0 ? "Saya" : "P" + (seat + 1) }}
              </button>
            </div>
          </div>
        </details>
        <button
          v-if="rest"
          class="link"
          @click="
            rules.auto = false;
            panel = 'Editor dek';
          "
        >
          Pilih {{ rest }} kartu untuk dibuang →
        </button>
        <p class="deal">
          {{ count }} kartu · {{ Math.floor(count / rules.players) }} per pemain
          · {{ rest }}
          {{
            rules.auto
              ? rules.random_discard
                ? "kartu dibuang acak"
                : "kartu tertinggi dibuang"
              : "tersisa"
          }}
        </p>
        <p v-if="!valid">
          {{
            !hasThree && automaticOpening
              ? "Semua 3 dibuang. Pilih pembuka manual."
              : "Sesuaikan kartu melalui Edit dek."
          }}
        </p>
        <template v-if="creating">
          <button
            class="gold full"
            :disabled="busy || !valid"
            @click="start('room')"
          >
            Buka ruang grup
          </button>
          <button class="full" @click="back" :disabled="busy">Batal</button>
        </template>
        <template v-else>
          <button
            class="gold full"
            :disabled="busy || !valid || !profile"
            @click="start('new')"
          >
            Main dengan bot &nbsp; →
          </button>
          <button
            class="full"
            @click="panel = 'Satu perangkat'"
            :disabled="busy || !valid || !profile"
          >
            Main bergantian · {{ rules.players }} pemain
          </button>
          <div v-if="profile && !profile.guest" class="row">
            <button :disabled="busy || !valid" @click="start('room')">
              Buat ruang
            </button>
            <input placeholder="Kode ruang" v-model="code" maxlength="10" />
            <button
              :disabled="busy"
              @click="send('join', { code: code.trim().toUpperCase() })"
            >
              Gabung
            </button>
          </div>
          <details v-if="profile && !profile.guest">
            <summary>Statistik & klasemen</summary>
            <p>
              {{ recent.filter((x) => x.done).length }} selesai dari
              {{ recent.length }} permainan terakhir.
            </p>
            <h3>Multiplayer · 10 teratas</h3>
            <p v-if="!profile.ranking.length">
              Belum ada pertandingan selesai.
            </p>
            <p v-for="(player, i) in profile.ranking" :key="i">
              {{ i + 1 }}. {{ player.name }} · {{ player.wins }} menang /
              {{ player.games }} main
            </p>
          </details>
          <details v-if="recent.length">
            <summary>Permainan terakhir</summary>
            <button
              class="full"
              v-for="item in recent"
              :key="item.code"
              @click="send('read', { code: item.code })"
            >
              {{ item.names.join(" · ") }} —
              {{ item.result || (item.done ? "Hasil" : "Lanjut") }}
            </button>
          </details>
        </template>
      </div>
    </section>
    <section v-else-if="g.removed" class="setup waiting">
      <h2>Anda dikeluarkan melalui voting</h2>
      <p>Hasil pertandingan Anda tercatat kalah.</p>
      <button @click="back">Kembali ke {{ inGroups ? "grup" : "lobi" }}</button>
    </section>
    <section v-else-if="g.stopped" class="setup waiting">
      <h2>Permainan dihentikan pemilik</h2>
      <button @click="back">Kembali ke {{ inGroups ? "grup" : "lobi" }}</button>
    </section>
    <section v-else-if="g.lobby" class="setup waiting">
      <h2>Menunggu pemain</h2>
      <p v-if="g.openingName">Pembuka · {{ g.openingName }}</p>
      <p v-if="g.clubTitle">Khusus anggota {{ g.clubTitle }}</p>
      <p v-if="g.clubTitle">
        Anggota bisa memilih meja ini di Grup saya lalu menekan Gabung tanpa
        mengetik kode.
      </p>
      <p v-else>Bagikan kode ruang ini</p>
      <h2>{{ g.code }}</h2>
      <p>{{ g.names.join(" · ") }} ({{ g.names.length }}/{{ g.players }})</p>
    </section>
    <section v-else class="play">
      <div class="row">
        <strong
          >PUTARAN {{ g.round }} {{ g.charity ? "· CHARITY" : "" }}</strong
        >
        <div class="tools">
          <button v-if="!g.done" @click="panel = 'Voting kick'">Kick</button>
          <button @click="panel = 'Obrolan'">
            Chat
            <span
              v-if="latestMessage && latestMessage.time > seen"
              aria-live="polite"
              aria-label="Pesan baru"
              >{{ latestMessage.sticker || "🔔" }}</span
            >
          </button>
          <button @click="panel = 'Riwayat'">Riwayat ↗</button>
          <button
            @click="toggleScreen"
            :aria-label="fullscreen ? 'Keluar layar penuh' : 'Layar penuh'"
            :title="fullscreen ? 'Keluar layar penuh' : 'Layar penuh'"
          >
            {{ fullscreen ? "↙" : "⛶" }}
          </button>
        </div>
      </div>
      <div class="felt" :class="{ many: g.names.length > 6 }">
        <div
          v-if="flight"
          class="flight"
          :key="g.version"
          :style="position(flight.player)"
        >
          <Card
            v-for="[c, f] in flight.moves"
            :key="c"
            :physical="c"
            :face="f"
          />
        </div>
        <div class="players">
          <div
            v-for="p in g.order"
            :key="g.code + p"
            class="seat-anchor"
            :style="position(p)"
            :class="{
              reverse: parseFloat(position(p).left) > 50,
              expanded: opponent === p && g.counts[p],
            }"
          >
            <button
              class="seat"
              :title="g.names[p]"
              :disabled="p === g.me || !g.counts[p] || g.done"
              :aria-expanded="
                p !== g.me && g.counts[p] ? opponent === p : undefined
              "
              @click="opponent = opponent === p ? undefined : p"
              :class="{
                current:
                  !g.done &&
                  !g.preparing &&
                  (g.offer?.card && !g.local
                    ? g.offer.pending.includes(p)
                    : p === g.turn),
                danger: p !== g.me && g.counts[p] > 0 && g.counts[p] <= 6,
                skip: g.skip.includes(p) && p !== g.turn,
                won: g.finish.includes(p),
              }"
            >
              <i
                v-if="p !== g.me && g.counts[p] && opponent !== p"
                class="mini-back"
                :key="g.counts[p]"
                aria-hidden="true"
                >♠</i
              >
              <b v-else>{{ g.names[p][0].toUpperCase() }}</b><span
                >{{ !g.local && p === g.me ? "Anda" : g.names[p]
                }}<small>{{
                  place(p) ||
                  (g.skip.includes(p) ? "Lewat · " : "") +
                    (p !== g.me && g.counts[p] <= 6 && g.counts[p] > 0
                      ? "⚠ "
                      : "") +
                    g.counts[p] +
                    " kartu"
                }}</small></span
              >
            </button>
            <div
              v-if="opponent === p && g.counts[p]"
              class="opponent"
              aria-hidden="true"
              :style="{ '--count': g.counts[p] }"
            >
              <i
                v-for="n in g.counts[p]"
                :key="n"
                :style="{ animationDelay: Math.min(n * 22, 350) + 'ms' }"
                >♠</i
              >
            </div>
            <button
              class="early-skip"
              v-if="opponent === p && g.local && g.skippable.includes(p)"
              :disabled="busy"
              @click="
                send('skip', { target: p });
                opponent = undefined;
              "
            >
              Lewat lebih awal · {{ g.names[p] }}
            </button>
            <SeatChat :player="p" :messages="g.chat ?? []" :paused="!!panel" />
          </div>
        </div>
        <div v-if="g.done" class="outcome">
          <h2>Hasil akhir</h2>
          <p v-for="p in standings" :key="p">
            {{ place(p) }} · {{ g.names[p] }}
          </p>
          <button class="gold" @click="back">
            Kembali ke {{ inGroups ? "grup" : "lobi" }}
          </button>
        </div>
        <template v-else>
          <div v-if="g.preparing" class="preparation">
            <strong>Persiapan</strong>
            <div>
              {{
                Math.min(60, Math.max(0, Math.ceil(g.preparing - now / 1000)))
              }}
              dtk
            </div>
            <small>{{
              g.local
                ? "Siapkan perangkat"
                : g.ready?.length + " / " + g.humans + " siap"
            }}</small>
            <button
              class="gold"
              :disabled="busy || g.ready?.includes(g.me)"
              @click="send('ready')"
            >
              Siap
            </button>
          </div>
          <div v-else-if="g.top" class="pile">
            <div>
              <Card
                v-for="[c, f] in g.top.moves"
                :key="c"
                :physical="c"
                :face="f"
              />
            </div>
            <p>{{ g.names[g.top.player] }} · {{ g.top.label }}</p>
          </div>
          <div v-else class="empty">
            <div>♠ ♥ ♣ ♦</div>
            Buka putaran
          </div>
          <div
            v-if="g.history.length && !g.history.at(-1)?.moves.length"
            class="last"
          >
            {{ g.names[g.history.at(-1)!.player] }} ·
            {{ g.history.at(-1)?.label }}
          </div>
          <div v-if="!g.preparing" class="turn">
            {{
              g.offer
                ? g.offer.card
                  ? "Voting penawaran"
                  : "Menawar · " + g.names[g.turn]
                : g.waris?.length
                  ? "WARIS · " + g.names[g.turn]
                  : g.turn < 0
                    ? "Menunggu langkah berikutnya"
                    : g.bombOnly && !covered && !hidden
                      ? "Kesempatan BOM Anda"
                      : myTurn && !g.local
                        ? "Giliran Anda"
                        : "Giliran " + g.names[g.turn]
            }}
            {{
              g.deadline
                ? " · " +
                  Math.max(0, Math.ceil(g.deadline - now / 1000)) +
                  " dtk"
                : ""
            }}
          </div>
        </template>
      </div>
      <template v-if="!g.done">
        <div v-if="g.vote" class="vote-panel">
          <strong>Keluarkan {{ g.names[g.vote.target] }}?</strong>
          <small
            >Suara rahasia ·
            {{ Math.max(0, Math.ceil(g.vote.until - now / 1000)) }} dtk</small
          >
          <template v-if="g.vote.eligible">
            <button :disabled="busy" @click="send('vote', { agree: false })">
              Tolak
            </button>
            <button
              class="gold"
              :disabled="busy"
              @click="send('vote', { agree: true })"
            >
              Setuju
            </button>
          </template>
          <span v-else>Menunggu hasil voting</span>
        </div>
        <div class="handoff" v-else-if="covered">
          <div class="backs" aria-label="Kartu tertutup">
            <i v-for="n in Math.min(7, g.counts[g.turn])" :key="n">♠</i>
          </div>
          <label v-if="g.offer?.card && g.offer.pending.length > 1">
            Pilih pemilih
            <select
              :value="voter ?? g.turn"
              @change="
                voter = Number(($event.target as HTMLSelectElement).value)
              "
            >
              <option v-for="p in g.offer.pending" :key="p" :value="p">
                {{ g.names[p] }}
              </option>
            </select>
          </label>
          <p v-else>
            Serahkan perangkat kepada <strong>{{ g.names[g.turn] }}</strong>
          </p>
          <button class="gold" :disabled="busy" @click="reveal">
            {{ g.waris?.length ? "Buka WARIS" : "Buka" }}
          </button>
        </div>
        <div
          v-else-if="
            hidden && g.hand.length && !g.duel.length && !g.waris?.length
          "
          class="handoff"
        >
          <div class="backs" aria-label="Kartu tertutup">
            <i v-for="n in Math.min(7, g.hand.length)" :key="n">♠</i>
          </div>
          <button class="gold" @click="hidden = false">Buka kartu</button>
        </div>
        <div v-else-if="g.waris?.length" class="waris-panel">
          <strong>WARIS · {{ g.names[g.turn] }}</strong>
          <template v-if="g.me === g.turn">
            <p>
              {{
                g.top?.label.startsWith("BOM")
                  ? "BOM Anda menang."
                  : "Kartu terakhir Anda tidak dikalahkan."
              }}
              Siapa yang membuka putaran {{ g.round + 1 }}?
            </p>
            <div class="waris-choices">
              <button
                v-for="p in g.waris"
                :key="p"
                :disabled="busy"
                @click="send('inherit', { target: p })"
              >
                {{ g.names[p] }} <small>{{ g.counts[p] }} kartu</small>
              </button>
            </div>
          </template>
          <p v-else>
            Menunggu {{ g.names[g.turn] }} menunjuk pembuka putaran berikutnya.
          </p>
        </div>
        <template v-else>
          <section v-if="g.offer" class="offer-panel" aria-live="polite">
            <div v-if="g.offer.card" class="offer-card">
              <Card :physical="g.offer.card[0]" :face="g.offer.card[1]" />
            </div>
            <div>
              <strong>{{
                g.offer.card
                  ? g.names[g.offer.owner] + " menawarkan kartu"
                  : "Penawaran · " + g.names[g.offer.owner]
              }}</strong>
              <p v-if="!g.offer.card && myTurn">
                Pilih satu kartu dari tangan Anda. Jika ditolak, kartu tetap di
                tangan.
              </p>
              <p>
                {{
                  g.offerMode === "auto"
                    ? "Jika semua setuju, kartu ini langsung membuka putaran berikutnya."
                    : "Jika semua setuju, penawar bebas memilih pembuka. Kartu ini tetap di tangan."
                }}
              </p>
              <p v-if="g.offer.card">
                {{ g.offer.accepted.length }} dari
                {{ g.offer.pending.length + g.offer.accepted.length }} setuju ·
                Menunggu
                {{ g.offer.pending.map((p) => g!.names[p]).join(", ") }}
                <small v-if="g.skip.includes(g.me)"
                  >Anda sudah lewat dan tidak ikut voting penawaran ini.</small
                >
              </p>
            </div>
          </section>
          <strong v-if="g.raiseOnly"
            >Nilai seri · Naikkan kartu atau lewat. Suit jika semua
            lewat.</strong
          >
          <PlayerHand
            v-if="!g.duel.length"
            :key="g.me"
            @choose="choose"
            @use-cards="useCards"
            @hide="hidden = true"
          />
          <div v-if="g.offer" class="controls">
            <template
              v-if="
                g.offer.card &&
                g.canVoteOffer &&
                g.offer.pending.includes(g.me) &&
                !g.skip.includes(g.me)
              "
            >
              <button :disabled="busy" @click="send('reject')">Tolak</button>
              <button class="gold" :disabled="busy" @click="send('accept')">
                Setuju
              </button>
            </template>
            <template
              v-else-if="
                !g.offer.card && g.me === g.offer.owner && g.me === g.turn
              "
            >
              <button :disabled="busy" @click="send('cancel_offer')">
                Tanpa tawaran
              </button>
              <button
                class="gold"
                :disabled="busy || selected.length !== 1"
                @click="send('offer', { moves: selected })"
              >
                Kirim tawaran
              </button>
            </template>
          </div>
          <div class="controls" v-else-if="g.duel.length">
            <span v-if="g.me !== g.turn">Menunggu hasil suit</span>
            <template v-else>
              Seri · Pilih suit
              <button
                v-for="(s, i) in signs"
                :key="s"
                :disabled="!myTurn"
                @click="send('play', { sign: i })"
              >
                {{ s }}
              </button>
            </template>
          </div>
          <div class="controls" v-else-if="!g.preparing">
            <button
              v-if="g.me === g.turn && g.bombHint?.length"
              :disabled="busy"
              @click="
                store.cancelHint();
                selected = g.bombHint.slice();
              "
            >
              Pilih BOM
            </button>
            <button :disabled="!myTurn" @click="send('hint')">
              ✧ {{ store.hintIndex ? "Petunjuk lain" : "Petunjuk" }}</button
            ><button
              v-if="store.hintIndex"
              :disabled="busy"
              @click="store.cancelHint"
            >
              Matikan petunjuk</button
            ><button
              :disabled="busy || (!myTurn && !g.skippable.includes(g.me))"
              @click="send(g.turn === g.me ? 'play' : 'skip')"
            >
              {{ g.bombOnly ? "Lewati BOM" : "Lewat" }}
            </button>
            <button
              v-if="!g.bombOnly && g.hand.length > 1"
              :disabled="
                !myTurn || !selected.length || selected.length >= g.hand.length
              "
              @click="send('play_offer', { moves: selected })"
            >
              Main &amp; tawarkan
            </button>
            <button
              class="gold"
              :disabled="!myTurn || !selected.length"
              @click="send('play', { moves: selected })"
            >
              {{ g.bombOnly ? "BOM" : "Mainkan" }} ({{ selected.length }})
            </button>
          </div>
        </template>
      </template>
    </section>
  </main>
  <aside v-if="error" role="alert">
    {{ error }}
    <button @click="profile ? (error = '') : home()">
      {{ profile ? "Tutup" : "Coba lagi" }}
    </button>
  </aside>
  <RulesGuide
    v-if="panel === 'Aturan'"
    :playing="!!g && !g.done && !g.lobby"
    @close="panel = ''"
  />
  <div v-else-if="panel" class="overlay" @click.self="panel = ''">
    <section class="setup modal" role="dialog" aria-modal="true">
      <div class="row">
        <h2>{{ panel }}</h2>
        <button aria-label="Tutup" @click="panel = ''">✕</button>
      </div>
      <template v-if="panel === 'Voting kick' && g">
        <p v-if="!g.kickTargets?.length" role="status">
          {{ g.kickReason || "Voting belum tersedia di meja ini." }}
        </p>
        <p v-else>
          Pilih lawan yang ingin dikeluarkan. Setiap lawan hanya bisa Anda
          usulkan sekali per pertandingan. Semua pemain aktif selain target
          harus menyetujui. Suara Anda otomatis setuju.
        </p>
        <button
          v-for="p in g.kickTargets"
          class="full"
          :key="p"
          :disabled="busy"
          @click="send('kick', { target: p })"
        >
          {{ g.names[p] }}
        </button>
      </template>
      <TableChat v-if="panel === 'Obrolan' && g" />
      <template v-if="panel === 'Satu perangkat'">
        <p>
          Isi nama berbeda untuk tiap kursi. Serahkan perangkat sebelum membuka
          kartu.
        </p>
        <label v-for="n in rules.players" :key="n"
          >Pemain {{ n }}
          <input v-model="localNames[n - 1]" maxlength="20" required
        /></label>
        <button
          class="gold full"
          :disabled="!named || busy"
          @click="
            panel = '';
            start('local');
          "
        >
          Mulai bergantian
        </button>
      </template>
      <template v-if="panel === 'Hentikan permainan'"
        ><p>Hentikan untuk seluruh pemain? Hasil tidak masuk klasemen.</p>
        <button
          class="gold full"
          @click="
            panel = '';
            send('stop');
          "
        >
          Ya, hentikan
        </button></template
      >
      <template v-if="panel === 'Editor dek'"
        ><p>{{ count }} aktif · {{ rest }} sisa</p>
        <label
          ><input type="checkbox" v-model="rules.auto" /> Buang sisa
          otomatis</label
        >
        <label v-if="rules.auto"
          >Cara membuang sisa
          <select v-model="rules.random_discard">
            <option :value="false">Buang kartu tertinggi</option>
            <option :value="true">Buang kartu acak</option>
          </select>
        </label>
        <p v-if="rules.auto && rules.random_discard">
          Server memilih {{ rest }} kartu secara acak sebelum membagikan kartu.
          Jika pembuka ditentukan oleh kartu 3, minimal satu kartu 3 tetap
          dimainkan.
        </p>
        <p v-else-if="rules.auto">
          Joker dibuang lebih dulu, lalu 2♠, 2♥, 2♣, 2♦ dan seterusnya.
        </p>
        <p>
          Ketuk kartu untuk mengeluarkannya. Ketuk lagi untuk mengembalikan.
        </p>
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
              @click="
                () => {
                  const c = (d - 1) * 54 + n - 1;
                  excluded = excluded.includes(c)
                    ? excluded.filter((v) => v !== c)
                    : [...excluded, c];
                }
              "
            >
              {{ n > 52 ? (n === 53 ? "JK merah" : "JK hitam") : label(n - 1) }}
            </button>
          </div>
        </div>
      </template>
      <template v-if="panel === 'Joker'"
        ><p>Pilih nilai joker</p>
        <div class="deck">
          <button
            v-for="n in 52"
            :key="n"
            :class="{ active: face === n - 1 }"
            @click="face = n - 1"
          >
            {{ ranks[Math.floor((n - 1) / 4)] }}{{ suits[(n - 1) % 4] }}
          </button>
        </div>
        <button
          class="gold full"
          @click="
            selected.push([joker, face]);
            nextJoker();
          "
        >
          Gunakan {{ label(face) }}
        </button></template
      >
      <RoundHistory
        v-if="panel === 'Riwayat' && g"
        :events="g.history"
        :manual="g.excluded ?? []"
        :automatic="g.discarded ?? []"
        :names="g.names"
        :done="g.done"
      />
    </section>
  </div>
</template>
