<script setup lang="ts">
import { ref, watch, onMounted } from "vue";
import { useTable } from "./store";
const store = useTable();
const message = ref("");
const log = ref<HTMLElement>();
function latest() {
  if (log.value) log.value.scrollTop = log.value.scrollHeight;
}
onMounted(latest);
watch(() => store.game?.chat?.at(-1)?.time, latest, { flush: "post" });
async function submit(sticker = "") {
  if (store.busy) return;
  await store.send("chat", sticker ? { sticker } : { message: message.value });
  if (!store.error && !sticker) message.value = "";
}
</script>
<template>
  <section v-if="store.game">
    <div ref="log" role="log">
      <p v-if="!store.game.chat?.length">Sapa pemain di meja ini.</p>
      <p v-for="m in store.game.chat" :key="m.time">
        <strong>{{ store.game.names[m.player] }}</strong>
        <span v-if="m.sticker">{{ m.sticker }}</span><template v-else>{{
          m.text
        }}</template>
      </p>
    </div>
    <template v-if="!store.game.done">
      <small>Kirim sebagai {{ store.game.names[store.game.me] }}</small>
      <div class="stickers">
        <button
          v-for="icon in ['👏', '😂', '🔥', '😮', '🤝', '😎']"
          :key="icon"
          :disabled="store.busy"
          @click="submit(icon)"
        >
          {{ icon }}
        </button>
      </div>
      <form @submit.prevent="submit()">
        <input
          aria-label="Pesan"
          v-model="message"
          placeholder="Tulis pesan…"
          maxlength="180"
        /><button class="gold" :disabled="store.busy || !message.trim()">
          Kirim
        </button>
      </form>
    </template>
  </section>
</template>
<style scoped>
[role="log"] {
  max-height: 40dvh;
  overflow: auto;
  overflow-wrap: anywhere;
  margin-bottom: 1rem;
}
strong {
  display: block;
  color: var(--gold);
  font-size: 13px;
}
span {
  font-size: 34px;
}
form,
.stickers {
  display: flex;
  gap: 6px;
  margin: 8px 0;
}
input {
  flex: 1;
}
.stickers button {
  font-size: 24px;
  padding: 4px;
  flex: 1;
}
</style>
