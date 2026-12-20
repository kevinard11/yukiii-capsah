<script setup lang="ts">
import { rank, suit, isJoker } from "./cards";
defineProps<{ face: number; physical?: number }>();
</script>
<template>
  <span class="card" :class="{ red: (face % 54) % 2 === 0 }">
    <b
      >{{ rank(face) }}<small>{{ suit(face) }}</small></b
    >
    <em>{{ suit(face) }}</em>
    <i v-if="physical !== undefined && isJoker(physical)">JOKER</i>
    <b
      >{{ rank(face) }}<small>{{ suit(face) }}</small></b
    >
  </span>
</template>
