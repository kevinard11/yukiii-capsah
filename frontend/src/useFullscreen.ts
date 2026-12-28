import { onMounted, onUnmounted, ref, type Ref } from "vue";

export function useFullscreen(error: Ref<string>) {
  const fullscreen = ref(false);
  function syncScreen() {
    fullscreen.value = !!document.fullscreenElement;
  }
  onMounted(() => document.addEventListener("fullscreenchange", syncScreen));
  onUnmounted(() =>
    document.removeEventListener("fullscreenchange", syncScreen),
  );
  async function toggleScreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      error.value = "Layar penuh tidak tersedia di browser ini.";
    }
  }
  return { fullscreen, toggleScreen };
}
