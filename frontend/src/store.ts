import { ref } from "vue";
import { defineStore } from "pinia";
import type { Move } from "./cards";
export type Event = {
  player: number;
  round: number;
  moves: Move[];
  label: string;
  signs?: number[];
  winner?: number;
};
type Summary = { code: string; result: string; names: string[]; done: boolean };
type Game = {
  code: string;
  lobby: boolean;
  local?: boolean;
  bombOnly?: boolean;
  waris?: number[];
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
    if (prev?.version !== g.version || prev?.turn !== g.turn || g.done) {
      selected.value = [];
      hintIndex.value = 0;
      previous = [];
    } else if (g.local && !g.hand.length && prev?.hand.length)
      g.hand = prev.hand;
    game.value = g;
  }
  function connect(code: string) {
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
        error.value = "";
        update(JSON.parse(e.data));
      }
    };
    socket.onclose = () => {
      if (ws === socket && !game.value?.done) {
        error.value = "Koneksi terputus. Menyambungkan ulang…";
        retry = window.setTimeout(() => connect(code), 3000);
      }
    };
  }
  async function send(action: string, body: Record<string, unknown> = {}) {
    if (busy.value) return;
    const version = game.value?.version;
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
        if (version !== game.value?.version) return;
        if (data.hint.length) {
          if (!hintIndex.value) previous = selected.value.slice();
          hintIndex.value++;
          selected.value = data.hint;
        }
        if (!data.hint.length) error.value = "Tidak ada saran. Coba lewat.";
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
  function home() {
    clearTimeout(retry);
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
    home,
    hintIndex,
    cancelHint,
  };
});
