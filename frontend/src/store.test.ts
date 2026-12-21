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
