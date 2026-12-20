<script setup lang="ts">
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
  waris: false,
  no_two: true,
  seconds: 0,
  level: "medium",
  auto: true,
});
const excluded = ref<number[]>([]),
  panel = ref(""),
  code = ref(""),
  joker = ref(-1),
  face = ref(0),
  now = ref(Date.now());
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
const valid = computed(
  () =>
    (hasThree.value || rules.first >= 0) &&
    count.value >= rules.players &&
    (rules.auto || !rest.value) &&
    rules.first < rules.players,
);
const myTurn = computed(
  () => g.value?.me === g.value?.turn && !g.value?.done && !busy.value,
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
  (v, old) => {
    opened.value = -1;
    if (panel.value === "Joker") panel.value = "";
    const event = g.value?.history.at(-1);
    if (old !== undefined && v !== old && event?.moves.length) {
      flight.value = event;
      clearTimeout(flightTimer);
      flightTimer = window.setTimeout(() => (flight.value = undefined), 650);
    }
  },
);
async function reveal() {
  const version = g.value?.version;
  await send("open");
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
    top: 50 + y + "%",
    "--dx": x + "cqw",
    "--dy": y + "cqh",
  };
}
function place(p: number) {
  const game = g.value!;
  const i = game.finish.indexOf(p);
  return i < 0
    ? game.results[p]
    : "#" + (i + 1) + (game.results[p]?.includes("BOM") ? " · BOM" : "");
}
function move(c: number) {
  return selected.value.find((m) => m[0] === c);
}
function choose(c: number) {
  if (move(c)) selected.value = selected.value.filter((m) => m[0] !== c);
  else if (selected.value.length < 5) {
    if (isJoker(c)) {
      joker.value = c;
      face.value = 0;
      panel.value = "Joker";
    } else selected.value.push([c, c % 54]);
  }
}
function start(action: string) {
  send(action, {
    names: action === "local" ? names.value : [],
    rules: {
      ...rules,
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
      <button v-if="g?.owner && !g.done" @click="panel = 'Hentikan permainan'">
        Stop
      </button>
      <button @click="panel = 'Aturan'">ⓘ Aturan</button
      ><button v-if="g" @click="home">← Lobi</button
      ><span v-else class="user">{{
        profile?.guest ? "Tamu" : profile?.name
      }}</span>
    </nav>
  </header>
  <main>
    <section v-if="!g" class="lobby">
      <div class="intro">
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
        <div class="pair">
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
          <div>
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
            ><select id="first" v-model="rules.first">
              <option :value="-1">3 tertinggi</option>
              <option v-for="n in rules.players" :key="n" :value="n - 1">
                {{ n === 1 ? "Saya" : "Pemain " + n }}
              </option>
            </select>
          </div>
        </div>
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
        <details>
          <summary>Aturan tambahan</summary>
          <div class="checks">
            <label><input type="checkbox" v-model="rules.bomb" /> BOM</label
            ><label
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
          <label
            >Timer giliran<select v-model="rules.seconds">
              <option :value="0">Tanpa batas</option>
              <option v-for="n in [15, 30, 60]" :key="n" :value="n">
                {{ n }} detik
              </option>
            </select></label
          >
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
          · {{ rest }} {{ rules.auto ? "kartu tertinggi dibuang" : "tersisa" }}
        </p>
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
        <p v-if="!valid">
          {{
            !hasThree && rules.first === -1
              ? "Semua 3 dibuang. Pilih pembuka manual."
              : "Sesuaikan kartu melalui Edit dek."
          }}
        </p>
        <template v-if="profile && !profile.guest"
          ><div class="row">
            <button :disabled="!valid" @click="start('room')">Buat ruang</button
            ><input
              placeholder="Kode ruang"
              v-model="code"
              maxlength="10"
            /><button
              @click="send('join', { code: code.trim().toUpperCase() })"
            >
              Gabung
            </button>
          </div></template
        >
        <details v-if="profile && !profile.guest">
          <summary>Statistik & klasemen</summary>
          <p>
            {{ profile.games.filter((x) => x.done).length }} selesai dari
            {{ profile.games.length }} permainan terakhir.
          </p>
          <h3>Multiplayer · 10 teratas</h3>
          <p v-if="!profile.ranking.length">Belum ada pertandingan selesai.</p>
          <p v-for="(player, i) in profile.ranking" :key="i">
            {{ i + 1 }}. {{ player.name }} · {{ player.wins }} menang /
            {{ player.games }} main
          </p>
        </details>
        <details v-if="profile?.games.length">
          <summary>Permainan terakhir</summary>
          <button
            class="full"
            v-for="item in profile.games"
            :key="item.code"
            @click="send('read', { code: item.code })"
          >
            {{ item.names.join(" · ") }} —
            {{ item.result || (item.done ? "Hasil" : "Lanjut") }}
          </button>
        </details>
      </div>
    </section>
    <section v-else-if="g.stopped" class="setup waiting">
      <h2>Permainan dihentikan pemilik</h2>
      <button @click="home">Kembali ke lobi</button>
    </section>
    <section v-else-if="g.lobby" class="setup waiting">
      <h2>Menunggu pemain</h2>
      <p>Bagikan kode ruang ini</p>
      <h2>{{ g.code }}</h2>
      <p>{{ g.names.join(" · ") }} ({{ g.names.length }}/{{ g.players }})</p>
    </section>
    <section v-else class="play">
      <div class="row">
        <strong>PUTARAN {{ g.round }} {{ g.charity ? "· CHARITY" : "" }}</strong
        ><button @click="panel = 'Riwayat'">Riwayat ↗</button>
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
            :key="p"
            class="seat"
            :style="position(p)"
            :title="g.names[p]"
            :class="{
              current: p === g.turn && !g.done,
              skip: g.skip.includes(p) && p !== g.turn,
              won: g.finish.includes(p),
            }"
          >
            <b>{{ g.names[p][0].toUpperCase() }}</b><span
              >{{ !g.local && p === g.me ? "Anda" : g.names[p]
              }}<small>{{
                place(p) ||
                (g.skip.includes(p) ? "Lewat" : g.counts[p] + " kartu")
              }}</small></span
            >
          </div>
        </div>
        <div v-if="g.done" class="outcome">
          <h2>Hasil akhir</h2>
          <p v-for="(name, p) in g.names" :key="p">
            {{ name }} · {{ place(p) || "Selesai" }}
          </p>
          <button class="gold" @click="home">Kembali ke lobi</button>
        </div>
        <template v-else>
          <div v-if="g.top" class="pile">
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
          <div v-if="g.history.length" class="last">
            {{ g.names[g.history.at(-1)!.player] }} ·
            {{ g.history.at(-1)?.label }}
          </div>
          <div class="turn">
            {{
              g.waris?.length
                ? "WARIS · " + g.names[g.turn]
                : g.bombOnly
                  ? "Kesempatan BOM · " + g.names[g.turn]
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
        <div class="handoff" v-if="covered">
          <div class="backs" aria-label="Kartu tertutup">
            <i v-for="n in Math.min(7, g.counts[g.turn])" :key="n">♠</i>
          </div>
          <p>
            Serahkan perangkat kepada <strong>{{ g.names[g.turn] }}</strong>
          </p>
          <button class="gold" :disabled="busy" @click="reveal">
            {{ g.waris?.length ? "Buka WARIS" : "Buka" }}
          </button>
        </div>
        <div v-else-if="g.waris?.length" class="waris-panel">
          <strong>WARIS · {{ g.names[g.turn] }}</strong>
          <template v-if="g.me === g.turn">
            <p>
              Kartu terakhir Anda tidak dikalahkan. Siapa yang membuka putaran
              {{ g.round + 1 }}?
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
          <PlayerHand v-if="!g.duel.length" :key="g.me" @choose="choose" />
          <div class="controls" v-if="g.duel.length">
            Seri · Pilih suit
            <button
              v-for="(s, i) in signs"
              :key="s"
              :disabled="!myTurn"
              @click="send('play', { sign: i })"
            >
              {{ s }}
            </button>
          </div>
          <div class="controls" v-else>
            <button :disabled="!myTurn" @click="send('hint')">
              ✧ {{ store.hintIndex ? "Petunjuk lain" : "Petunjuk" }}</button
            ><button
              v-if="store.hintIndex"
              :disabled="busy"
              @click="store.cancelHint"
            >
              Matikan petunjuk</button
            ><button :disabled="!myTurn" @click="send('play')">
              {{ g.bombOnly ? "Lewati BOM" : "Lewat" }}</button
            ><button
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
  <div v-if="panel" class="overlay" @click.self="panel = ''">
    <section class="setup modal" role="dialog" aria-modal="true">
      <div class="row">
        <h2>{{ panel }}</h2>
        <button aria-label="Tutup" @click="panel = ''">✕</button>
      </div>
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
        <p>
          Buang otomatis mengambil Joker lebih dulu, lalu 2♠, 2♥, 2♣, 2♦ dan
          seterusnya. Ketuk kartu untuk mengeluarkannya. Ketuk lagi untuk
          mengembalikan.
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
            panel = '';
          "
        >
          Gunakan {{ label(face) }}
        </button></template
      >
      <template v-if="panel === 'Aturan'"
        ><h3>Urutan kartu</h3>
        <p>
          3 sampai A, lalu 2. Jika sama, ♦ &lt; ♣ &lt; ♥ &lt; ♠. Pilih nilai
          joker sebelum bermain.
        </p>
        <h3>Kombinasi</h3>
        <p>
          Balas dengan jumlah yang sama. Mainkan satuan, pasangan, tiga sejenis
          atau lima kartu. Urutan lima kartu dari rendah ke tinggi adalah
          straight, flush, full house, straight flush, lalu empat sejenis + satu
          kartu. Dalam straight, 2 hanya boleh di awal.
        </p>
        <h3>WARIS</h3>
        <p>
          Aktifkan sebelum bermain. Jika kartu terakhir tidak dikalahkan,
          pemenang menunjuk satu pemain yang masih memegang kartu, termasuk yang
          lewat. Bot atau waktu habis mengikuti urutan meja. BOM tetap mengikuti
          aturan Charity.
        </p>
        <h3>Lewat dan BOM</h3>
        <p>
          Setelah lewat, hanya BOM yang bisa dimainkan. Kalahkan single 2 dengan
          empat simbol satu angka atau royal flush. Pelaku BOM menang dan keluar
          bersama korban. Pemain tersisa lanjut Charity. Hindari menyisakan satu
          kartu 2 untuk penutup.
        </p></template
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
