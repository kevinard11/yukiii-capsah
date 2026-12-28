<script setup lang="ts">
import Card from "./PlayingCard.vue";
import { storeToRefs } from "pinia";
import { useTable } from "./store";
import { toRefs } from "vue";
import type { GameSetup } from "./useGameSetup";
type LobbySetup = Pick<
  GameSetup,
  | "creating"
  | "firstMember"
  | "groupMembers"
  | "recent"
  | "rules"
  | "seats"
  | "code"
  | "count"
  | "rest"
  | "hasThree"
  | "automaticOpening"
  | "valid"
  | "swap"
  | "start"
>;
const props = defineProps<{ setup: LobbySetup }>();
const panel = defineModel<string>("panel", { required: true });
const emit = defineEmits(["back"]);
const store = useTable();
const { profile, busy } = storeToRefs(store);
const { send } = store;
const {
  creating,
  firstMember,
  groupMembers,
  recent,
  rules,
  seats,
  code,
  count,
  rest,
  hasThree,
  automaticOpening,
  valid,
} = toRefs(props.setup);
const { swap, start } = props.setup;
function openGroups() {
  location.hash = "grup";
}
</script>

<template>
  <section class="lobby">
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
            >Balas single 2 dengan empat kartu seangka bersimbol ♦ ♣ ♥ ♠.</small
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
            ><input type="checkbox" v-model="rules.shuffle" /> Kursi acak</label
          ><label
            ><input type="checkbox" v-model="rules.no_two" /> Larang tutup
            single 2</label
          >
        </div>
        <div v-if="!rules.shuffle">
          <button
            @click="seats = Array.from({ length: rules.players }, (_, i) => i)"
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
        {{ count }} kartu · {{ Math.floor(count / rules.players) }} per pemain ·
        {{ rest }}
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
        <button class="full" @click="emit('back')" :disabled="busy">
          Batal
        </button>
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
          <p v-if="!profile.ranking.length">Belum ada pertandingan selesai.</p>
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
</template>
