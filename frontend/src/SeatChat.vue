<script setup lang="ts">
import { ref, watch, onUnmounted } from "vue";
import type { ChatMessage } from "./store";
const props = defineProps<{
  messages: ChatMessage[];
  player: number;
  paused: boolean;
}>();
// Mulai dari pesan terakhir saat masuk agar riwayat tidak diputar ulang.
let cursor = props.messages.at(-1)?.time ?? 0;
const queue = ref<ChatMessage[]>([]);
let timer: number | undefined;
watch(
  () => props.messages.at(-1)?.time,
  () => {
    const fresh = props.messages.filter(
      (m) => m.time > cursor && m.player === props.player,
    );
    cursor = props.messages.at(-1)?.time ?? cursor;
    queue.value.push(...fresh);
  },
);
watch(
  () => [props.paused, queue.value[0]?.time] as const,
  ([paused, time], old) => {
    if (old && old[0] === paused && old[1] === time) return;
    clearTimeout(timer);
    if (!paused && time)
      timer = window.setTimeout(() => queue.value.shift(), 3500);
  },
);
onUnmounted(() => clearTimeout(timer));
</script>
<template>
  <span
    v-if="!paused && queue.length"
    :key="queue[0].time"
    class="seat-chat"
    role="status"
    :class="{ sticker: queue[0].sticker }"
  >
    {{ queue[0].sticker || queue[0].text }}
  </span>
</template>
<style scoped>
.seat-chat {
  position: absolute;
  left: calc(100% + 6px);
  top: 50%;
  translate: 0 -50%;
  background: #fff5d7;
  color: #132d26;
  font-size: 13px;
  font-weight: 600;
  width: max-content;
  max-width: min(170px, 32cqw);
  border-radius: 14px 14px 14px 2px;
  padding: 7px 10px;
  box-shadow: 0 4px 16px #001b1c55;
  overflow-wrap: anywhere;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  pointer-events: none;
  animation: bubble 3.5s ease both;
}
.sticker {
  font-size: 30px;
  padding: 1px 7px;
}
.reverse .seat-chat {
  left: auto;
  right: calc(100% + 6px);
  border-radius: 14px 14px 2px 14px;
}
@keyframes bubble {
  0% {
    opacity: 0;
    transform: translateY(7px) scale(0.6);
  }
  12% {
    opacity: 1;
    transform: scale(1.06);
  }
  20%,
  80% {
    opacity: 1;
    transform: scale(1);
  }
  100% {
    opacity: 0;
    transform: translateY(-12px) scale(0.92);
  }
}
</style>
