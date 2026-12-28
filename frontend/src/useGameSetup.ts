import { computed, reactive, ref } from "vue";
import { storeToRefs } from "pinia";
import { useTable } from "./store";

export function useGameSetup() {
  const store = useTable();
  const { profile } = storeToRefs(store);
  const { send } = store;
  const code = ref("");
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
  const excluded = ref<number[]>([]);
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
  const localNames = ref(Array.from({ length: 10 }, () => ""));
  const names = computed(() =>
    localNames.value.slice(0, rules.players).map((n) => n.trim()),
  );
  const named = computed(
    () =>
      names.value.every(Boolean) &&
      new Set(names.value.map((n) => n.toLowerCase())).size === rules.players,
  );
  function start(action: string) {
    send(action, {
      first_member:
        action === "room" && creating.value ? firstMember.value : "",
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

  return reactive({
    creating,
    firstMember,
    groupMembers,
    recent,
    rules,
    excluded,
    seats,
    code,
    manualDiscards,
    count,
    rest,
    hasThree,
    automaticOpening,
    valid,
    localNames,
    named,
    swap,
    start,
  });
}
export type GameSetup = ReturnType<typeof useGameSetup>;
