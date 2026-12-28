import time

from .engine.cards import require


def send_chat(state, seat, a):
    message = a.message.strip()
    require(
        not state["done"] and bool(message) != bool(a.sticker),
        "Kirim teks atau satu stiker.",
    )
    messages = state.setdefault("chat", [])
    now = time.time()
    require(
        not any(m["player"] == seat and now - m["time"] < 0.6 for m in messages),
        "Tunggu sebentar sebelum mengirim lagi.",
    )
    messages.append(
        {
            "player": seat,
            "text": message,
            "sticker": a.sticker,
            "time": now,
        }
    )
    state["chat"] = messages[-40:]
