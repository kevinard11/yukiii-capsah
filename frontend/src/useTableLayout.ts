import { computed, onUnmounted, ref, watch } from "vue";
import type { Event as PlayEvent } from "./store";
import { storeToRefs } from "pinia";
import { useTable } from "./store";

export function useTableLayout() {
  const { game: g } = storeToRefs(useTable());
  const opponent = ref<number>();
  watch(
    () => [g.value?.me, g.value?.code, g.value?.done] as const,
    (next, prev) => {
      if (next.some((v, i) => v !== prev[i])) opponent.value = undefined;
    },
  );
  const flight = ref<PlayEvent>();
  let flightTimer: number;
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
  onUnmounted(() => clearTimeout(flightTimer));
  function position(p: number) {
    const game = g.value!;
    const angle =
      (2 *
        Math.PI *
        (game.order.indexOf(p) -
          game.order.indexOf(game.local ? 0 : game.me))) /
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
  return { opponent, flight, position, standings, place };
}
