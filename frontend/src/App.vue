<script setup lang="ts">
import SuggestionBox from "./SuggestionBox.vue";
import RulesGuide from "./RulesGuide.vue";
import ClubPanel from "./ClubPanel.vue";
import SeatChat from "./SeatChat.vue";
import TableChat from "./TableChat.vue";
import GameLobby from "./GameLobby.vue";
import DeckEditor from "./DeckEditor.vue";
import HintControls from "./HintControls.vue";
import { useGameSetup } from "./useGameSetup";
import { computed, ref, watch, toRefs, onMounted, onUnmounted } from "vue";
import { storeToRefs } from "pinia";
import { useTable } from "./store";
import RoundHistory from "./RoundHistory.vue";
import PlayerHand from "./PlayerHand.vue";
import Card from "./PlayingCard.vue";
import { suits, ranks, label } from "./cards";
import { useFullscreen } from "./useFullscreen";
import { useTableLayout } from "./useTableLayout";
import { useCardSelection } from "./useCardSelection";
const store = useTable();
const { game: g, profile, busy, error, selected } = storeToRefs(store);
const { send, home } = store;
const groupRoute = ref(location.hash === "#grup");
const inGroups = computed(
  () => groupRoute.value && profile.value && !profile.value.guest,
);
const setup = useGameSetup();
const { creating, firstMember, rules, localNames, named } = toRefs(setup);
const { start } = setup;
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
const { fullscreen, toggleScreen } = useFullscreen(error);
const { opponent, flight, position, standings, place } = useTableLayout();
const panel = ref("");
const now = ref(Date.now());
const seen = ref(0);
const latestMessage = computed(() => g.value?.chat?.at(-1));
watch([panel, latestMessage], ([open, last]) => {
  if (open === "Obrolan" || !last) seen.value = last?.time ?? 0;
});
const signs = ["Batu", "Gunting", "Kertas"];
const myTurn = computed(
  () =>
    g.value?.me === g.value?.turn &&
    !g.value?.done &&
    !g.value?.preparing &&
    !busy.value,
);
const { face, choose, useCards, confirmJoker } = useCardSelection(
  panel,
  myTurn,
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
watch(
  () => g.value?.version,
  () => {
    opened.value = -1;
    voter.value = undefined;
  },
);
async function reveal() {
  const version = g.value?.version;
  await send("open", { target: voter.value });
  if (version !== undefined && version === g.value?.version && !error.value)
    opened.value = version;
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
    <GameLobby
      v-else-if="!g"
      :setup="setup"
      v-model:panel="panel"
      @back="back"
    />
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
            <HintControls :disabled="!myTurn" />
            <button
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
      <DeckEditor v-if="panel === 'Editor dek'" :setup="setup" />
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
        <button class="gold full" @click="confirmJoker">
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
