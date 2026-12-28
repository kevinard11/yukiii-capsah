import { ref, watch, type Ref } from "vue";
import { isJoker } from "./cards";
import { storeToRefs } from "pinia";
import { useTable } from "./store";

export function useCardSelection(
  panel: Ref<string>,
  myTurn: Readonly<Ref<boolean>>,
) {
  const store = useTable();
  const { game: g, selected } = storeToRefs(store);
  const joker = ref(-1);
  const face = ref(0);
  watch(
    () => g.value?.version,
    () => {
      if (panel.value === "Joker" && !g.value?.hand.includes(joker.value)) {
        pendingJokers = [];
        panel.value = "";
      }
    },
  );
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

  function confirmJoker() {
    selected.value.push([joker.value, face.value]);
    nextJoker();
  }
  return { face, choose, useCards, confirmJoker };
}
