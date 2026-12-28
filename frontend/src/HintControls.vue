<script setup lang="ts">
import { useTable } from "./store";
defineProps<{ disabled: boolean }>();
const store = useTable();
</script>

<template>
  <button :disabled="disabled" @click="store.send('hint')">
    ✧ {{ store.hintIndex ? "Petunjuk lain" : "Petunjuk" }}
  </button>
  <slot />
  <button
    v-if="store.hintIndex"
    :disabled="store.busy"
    @click="store.cancelHint"
  >
    Matikan petunjuk
  </button>
</template>
