import { createPinia, setActivePinia } from "pinia";
import { it, expect, vi, afterEach } from "vitest";
import { useTable } from "./store";
afterEach(() => vi.unstubAllGlobals());
it("mempertahankan pilihan Joker ketika lawan bermain dan menghapus kartu yang sudah dimainkan", async () => {
  setActivePinia(createPinia());
  const store = useTable();
  const initial = {
    code: "table",
    me: 0,
    turn: 1,
    hand: [52, 3, 5],
    version: 0,
    history: [],
  };
  const socket = { onmessage: vi.fn() };
  vi.stubGlobal("location", { origin: "http://localhost" });
  vi.stubGlobal(
    "WebSocket",
    class {
      constructor() {
        return socket;
      }
    },
  );
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => initial }));
  await store.send("read");
  store.selected = [
    [52, 9],
    [3, 3],
  ];
  const history = [{ player: 1, moves: [[0, 0]] }];
  socket.onmessage({
    data: JSON.stringify({ ...initial, turn: 0, version: 1, history }),
  });
  expect(store.selected).toEqual([
    [52, 9],
    [3, 3],
  ]);
  socket.onmessage({
    data: JSON.stringify({
      ...initial,
      hand: [3, 5],
      version: 2,
      history: [...history, { player: 0, moves: [[52, 9]] }],
    }),
  });
  expect(store.selected).toEqual([[3, 3]]);
});

it("mengembalikan pilihan manual saat persiapan selesai tanpa perubahan versi", async () => {
  setActivePinia(createPinia());
  const store = useTable();
  const initial = {
    code: "prep",
    me: 1,
    turn: 0,
    hand: [0, 1, 8],
    version: 0,
    history: [],
    preparing: 100,
  };
  const responses = [
    initial,
    {
      hint: [
        [0, 0],
        [1, 1],
      ],
    },
    { ...initial, preparing: undefined },
  ];
  vi.stubGlobal("fetch", async () => ({
    ok: true,
    json: async () => responses.shift(),
  }));
  await store.send("ready");
  store.selected = [[8, 8]];
  await store.send("hint");
  expect(store.selected).toEqual([
    [0, 0],
    [1, 1],
  ]);
  await store.send("ready");
  expect(store.hintIndex).toBe(0);
  expect(store.selected).toEqual([[8, 8]]);
});
