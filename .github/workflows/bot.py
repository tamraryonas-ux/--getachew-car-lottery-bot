import json
import os
import time
import requests
from datetime import datetime, timedelta

# ቀጥታ የተቀመጡ መረጃዎች (Secrets አያስፈልግም)
BOT_TOKEN = "9096343681:AAFseoBn3indTql1E95SYCcTvxtIAC1lJQY"
ADMIN_CHAT_ID = 8946406012

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
STATE_FILE = "state.json"

CARS = {
    "leopard8": {
        "name": "Leopard 8",
        "price": 8000,
        "photo": "https://i.ibb.co/HLhNb922/IMG-20261229-075829-720.jpg",
    },
    "byd": {
        "name": "BYD",
        "price": 3500,
        "photo": "https://i.ibb.co/KjrcFynM/IMG-20261229-075826-364.jpg",
    },
    "hilux": {
        "name": "Hilux",
        "price": 3500,
        "photo": "https://i.ibb.co/svgz2Pt8/IMG-20261229-075821-973.jpg",
    },
}

PAYMENT_INFO = (
    "የክፍያ መረጃ:\n"
    "ባንክ: የኢትዮጵያ ንግድ ባንክ (CBE)\n"
    "አካውንት: 1000829147452\n"
    "ስም: Getachew fekadu jrata\n"
    "ስልክ: 0993937032 (Getachew)"
)

LOCK_MINUTES = 20
CYCLE_HOURS = 5


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "cycle_start": datetime.utcnow().isoformat(),
        "locks": {},      # key: "car:num" -> iso expiry
        "sold": {},       # key: "car:num" -> user_id
        "user_draft": {}, # user_id -> {"car": ..., "num": ...}
    }


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def tg(method, payload=None, files=None):
    try:
        if files:
            r = requests.post(f"{API_URL}/{method}", data=payload, files=files, timeout=30)
        else:
            r = requests.post(f"{API_URL}/{method}", json=payload, timeout=30)
        return r.json()
    except Exception as e:
        print("TG error:", e)
        return None


def send_msg(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return tg("sendMessage", payload)


def send_photo(chat_id, photo_url, caption, reply_markup=None):
    payload = {"chat_id": chat_id, "photo": photo_url, "caption": caption}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return tg("sendPhoto", payload)


def cleanup_locks(state):
    now = datetime.utcnow()
    expired = [k for k, exp in state["locks"].items() if datetime.fromisoformat(exp) <= now]
    for k in expired:
        del state["locks"][k]


def main_menu_keyboard():
    return {
        "keyboard": [
            [{"text": "Leopard 8 (8,000 ብር)"}],
            [{"text": "BYD (3,500 ብር)"}, {"text": "Hilux (3,500 ብር)"}],
            [{"text": "የክፍያ መረጃ"}],
        ],
        "resize_keyboard": True,
    }


def handle_update(upd, state):
    if "message" in upd:
        msg = upd["message"]
        chat_id = msg["chat"]["id"]
        user_id = str(msg["from"]["id"])
        text = (msg.get("text") or "").strip()

        if text == "/start":
            send_msg(
                chat_id,
                "እንኳን ወደ ጌታቸው ፍቃዱ ጅርታ የመኪና እጣ / እቁብ ቦት በደህና መጡ!\n"
                "ቁጥሮች: 0 - 3999 | የ20 ደቂቃ Lock\n"
                "መኪና ይምረጡ:",
                main_menu_keyboard(),
            )
            return

        if text == "የክፍያ መረጃ":
            send_msg(chat_id, PAYMENT_INFO, main_menu_keyboard())
            return

        car_map = {
            "Leopard 8 (8,000 ብር)": "leopard8",
            "BYD (3,500 ብር)": "byd",
            "Hilux (3,500 ብር)": "hilux",
        }
        if text in car_map:
            car_key = car_map[text]
            car = CARS[car_key]
            state["user_draft"][user_id] = {"car": car_key}
            send_photo(
                chat_id,
                car["photo"],
                f"{car['name']} — ዋጋ: {car['price']:,} ብር\n"
                "ከ 0 እስከ 3999 ያለ ቁጥር ይጻፉ (ለምሳሌ: 125):",
            )
            return

        if text.isdigit():
            num = int(text)
            if not (0 <= num <= 3999):
                send_msg(chat_id, "እባክዎ ከ 0 እስከ 3999 ያለ ቁጥር ብቻ ያስገቡ።")
                return
            draft = state["user_draft"].get(user_id)
            if not draft or "car" not in draft:
                send_msg(chat_id, "መጀመሪያ መኪና ይምረጡ።", main_menu_keyboard())
                return

            car_key = draft["car"]
            key = f"{car_key}:{num}"
            cleanup_locks(state)

            if key in state["sold"]:
                send_msg(chat_id, f"ቁጥር {num} ተሽጧል። ሌላ ቁጥር ይምረጡ።")
                return
            if key in state["locks"] and state["locks"][key] != user_id:
                send_msg(chat_id, f"ቁጥር {num} ለ20 ደቂቃ ተይዟል (Locked)። ሌላ ቁጥር ይሞክሩ።")
                return

            expiry = (datetime.utcnow() + timedelta(minutes=LOCK_MINUTES)).isoformat()
            state["locks"][key] = expiry
            draft["num"] = num
            state["user_draft"][user_id] = draft
            send_msg(
                chat_id,
                f"ቁጥር {num} ({CARS[car_key]['name']}) ለ20 ደቂቃ ተይዟል።\n\n"
                f"{PAYMENT_INFO}\n\n"
                "ክፍያ ከፈጸሙ በኋላ ደረሰኝ ፎቶ (screenshot) ይላኩ።",
            )
            return

        if "photo" in msg:
            draft = state["user_draft"].get(user_id)
            if not draft or "num" not in draft:
                send_msg(chat_id, "መጀመሪያ መኪና እና ቁጥር ይምረጡ።", main_menu_keyboard())
                return
            photo_id = msg["photo"][-1]["file_id"]
            car_key = draft["car"]
            num = draft["num"]
            tg(
                "sendPhoto",
                {
                    "chat_id": ADMIN_CHAT_ID,
                    "photo": photo_id,
                    "caption": (
                        "አዲስ የክፍያ ደረሰኝ!\n"
                        f"ተጠቃሚ ID: {user_id}\n"
                        f"መኪና: {CARS[car_key]['name']} ({CARS[car_key]['price']:,} ብር)\n"
                        f"ቁጥር: {num}\n"
                        f"ለማጽደቅ: /approve {car_key} {num} {user_id}"
                    ),
                },
            )
            send_msg(chat_id, "ደረሰኝዎ ለአድሚን ተልኳል። እስኪረጋገጥ ይጠብቁ።")
            return

        if str(chat_id) == str(ADMIN_CHAT_ID) and text.startswith("/approve "):
            parts = text.split()
            if len(parts) == 4:
                _, car_key, num_str, target_user = parts
                key = f"{car_key}:{num_str}"
                state["sold"][key] = target_user
                state["locks"].pop(key, None)
                send_msg(chat_id, f"ጸድቋል: {key} ለተጠቃሚ {target_user}")
                send_msg(target_user, f"ክፍያዎ ተረጋግጧል! ቁጥር {num_str} የእርስዎ ሆኗል።")
            return


def run():
    state = load_state()
    offset = 0
    end_time = time.time() + (CYCLE_HOURS * 3600) - 120

    # ቀድሞ ያለ webhook ካለ ለማጽዳት
    tg("deleteWebhook", {"drop_pending_updates": False})

    while time.time() < end_time:
        cleanup_locks(state)
        resp = tg("getUpdates", {"offset": offset, "timeout": 25})
        if resp and resp.get("ok"):
            for upd in resp.get("result", []):
                offset = upd["update_id"] + 1
                handle_update(upd, state)
                save_state(state)
        save_state(state)
        time.sleep(1)


if __name__ == "__main__":
    run()
