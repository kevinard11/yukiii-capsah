import { ref } from "vue";
import { defineStore } from "pinia";
import type { Move } from "./cards";
export type Event = {
  early?: boolean;
  player: number;
  round: number;
  moves: Move[];
  label: string;
  signs?: number[];
  winner?: number;
  offered?: Move;
  skipped?: number[];
  autoSkipped?: number[];
};
type Summary = {
  clubTitle?: string | null;
  code: string;
  result: string;
  names: string[];
  done: boolean;
};
export type ChatMessage = {
  player: number;
  text: string;
  sticker: string;
  time: number;
};
type Club = {
  code: string;
  title: string;
  joined: boolean;
  owner: boolean;
  members: { memberKey: string; name: string; score: number }[];
  rooms: {
    code: string;
    host: string;
    occupied: number;
    capacity: number;
    seated: boolean;
    reserved: boolean;
    openingName?: string | null;
  }[];
  requests: { name: string; ticket: string }[];
};
type Game = {
  openingName?: string | null;
  clubTitle?: string;
  removed?: boolean;
  kickTargets: number[];
  kickReason?: string;
  vote?: { target: number; until: number; eligible: boolean };
  bombVictims?: number[];
  code: string;
  lobby: boolean;
  local?: boolean;
  raiseOnly?: boolean;
  bombOnly?: boolean;
  bombHint?: Move[];
  waris?: number[];
  canVoteOffer: boolean;
  offerMode: "auto" | "show";
  offer?: {
    owner: number;
    card: Move | null;
    pending: number[];
    accepted: number[];
  };
  owner: boolean;
  stopped?: boolean;
  excluded?: number[];
  discarded?: number[];
  players: number;
  names: string[];
  me: number;
  turn: number;
  order: number[];
  hand: number[];
  groups: Record<number, number>;
  preparing?: number;
  ready?: number[];
  humans: number;
  skippable: number[];
  chat?: ChatMessage[];
  counts: number[];
  round: number;
  top?: Event;
  history: Event[];
  version: number;
  skip: number[];
  results: string[];
  finish: number[];
  charity: boolean;
  done: boolean;
  duel: number[];
  deadline: number;
};
export const useTable = defineStore("table", () => {
  const game = ref<Game>(),
    profile = ref<{
      clubs: Club[];
      guest: boolean;
      name: string;
      games: Summary[];
      ranking: { name: string; wins: number; games: number }[];
    }>(),
    error = ref(""),
    busy = ref(false),
    selected = ref<Move[]>([]);
  let ws: WebSocket | undefined, retry: number | undefined;
  const hintIndex = ref(0);
  let previous: Move[] = [];
  function cancelHint() {
    if (hintIndex.value) selected.value = previous;
    hintIndex.value = 0;
  }
  function update(g: Game) {
    const prev = game.value;
    if (prev && prev.code === g.code && prev.version > g.version) return;
    const sameSeat = prev?.code === g.code && prev.me === g.me;
    if (sameSeat && prev.preparing && !g.preparing) cancelHint();
    const events =
      sameSeat && g.version > prev.version
        ? g.history.slice(prev.history.length)
        : [];
    const handoff =
      g.local &&
      sameSeat &&
      g.version > prev.version &&
      (!events.length || events.some((e) => !e.early));
    if (
      sameSeat &&
      !handoff &&
      g.local &&
      !g.done &&
      !g.hand.length &&
      prev.hand.length
    ) {
      g.hand = prev.hand;
      g.groups = prev.groups;
      g.bombOnly = prev.bombOnly;
      g.bombHint = prev.bombHint;
    }
    if (
      !sameSeat ||
      handoff ||
      g.done ||
      (prev.offer?.owner === g.me && !g.offer)
    ) {
      selected.value = [];
      previous = [];
      hintIndex.value = 0;
    } else if (g.hand) {
      // Aksi lawan tidak membatalkan pilihan manual, termasuk deklarasi Joker.
      selected.value = selected.value.filter(([id]) => g.hand.includes(id));
      if (events.length) {
        previous = [];
        hintIndex.value = 0;
      }
    }
    game.value = g;
  }
  let failures = 0;
  function connect(code: string) {
    clearTimeout(retry);
    ws?.close();
    // Gunakan origin halaman agar HTTPS selalu terhubung melalui WSS.
    const endpoint = new URL(
      `/ws/capsah-banting/${encodeURIComponent(code)}`,
      location.origin,
    );
    endpoint.protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(endpoint);
    ws = socket;
    socket.onmessage = (e) => {
      if (socket === ws) {
        failures = 0;
        if (error.value.startsWith("Koneksi terputus")) error.value = "";
        update(JSON.parse(e.data));
      }
    };
    socket.onclose = (event) => {
      if (ws === socket && game.value?.code === code && !game.value.done) {
        if (event.code === 1008) {
          error.value = "Akses meja berakhir. Periksa sesi dan masuk kembali.";
          return;
        }
        error.value = "Koneksi terputus. Menyambungkan ulang…";
        // Beri jeda berbeda agar semua pemain tidak menyambung serentak.
        const delay = Math.min(15000, 1000 * 2 ** Math.min(failures++, 4));
        retry = window.setTimeout(
          () => connect(code),
          delay + Math.random() * 600,
        );
      }
    };
  }
  async function send(action: string, body: Record<string, unknown> = {}) {
    if (busy.value) return;
    const version = game.value?.version;
    const preparing = game.value?.preparing;
    busy.value = true;
    error.value = "";
    try {
      const r = await fetch("/api/capsah-banting", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action,
          offset: hintIndex.value,
          version: game.value?.version,
          code: game.value?.code,
          ...body,
        }),
      });
      const data = await r.json();
      if (!r.ok) {
        error.value =
          typeof data.detail === "string"
            ? data.detail
            : "Periksa pengaturan permainan.";
        return;
      }
      if (action.startsWith("club_") && profile.value) {
        profile.value.clubs = data.clubs;
        return;
      }
      if (action === "list") {
        if (data.guest && new URLSearchParams(location.search).has("account")) {
          error.value =
            "Sesi KevInside belum terbaca. Periksa login dan sambungan backend.";
          return;
        }
        profile.value = data;
        return;
      }
      if (data.hint) {
        // Persiapan bisa berakhir tanpa mengubah versi riwayat.
        if (
          version !== game.value?.version ||
          preparing !== game.value?.preparing
        )
          return;
        if (data.hint.length) {
          if (!hintIndex.value) previous = selected.value.slice();
          hintIndex.value++;
          selected.value = data.hint;
        }
        if (!data.hint.length)
          error.value = preparing
            ? "Tidak ada saran lagi di dek utama."
            : "Tidak ada saran. Coba lewat.";
        return;
      }
      update(data);
      if (
        ["room", "join", "new", "local", "read"].includes(action) &&
        !data.done
      )
        connect(data.code);
    } catch {
      error.value = "Meja belum bisa dihubungi. Coba lagi.";
    } finally {
      busy.value = false;
    }
  }
  // Pembaruan lobi tidak mengunci tombol atau menimpa respons aksi yang lebih baru.
  let refreshing = false;
  async function refreshClubs() {
    const current = profile.value?.clubs;
    if (!current || refreshing || busy.value || game.value || document.hidden)
      return;
    refreshing = true;
    try {
      const res = await fetch("/api/capsah-banting", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "club_list" }),
      });
      if (!res.ok) return false;
      const data = await res.json();
      if (!busy.value && !game.value && profile.value?.clubs === current)
        profile.value.clubs = data.clubs;
      return true;
    } catch {
      return false;
    } finally {
      refreshing = false;
    }
  }
  function home() {
    clearTimeout(retry);
    failures = 0;
    const socket = ws;
    ws = undefined;
    socket?.close();
    hintIndex.value = 0;
    previous = [];
    game.value = undefined;
    selected.value = [];
    send("list");
  }
  return {
    game,
    profile,
    busy,
    error,
    selected,
    send,
    refreshClubs,
    home,
    hintIndex,
    cancelHint,
  };
});
