import json
import os
import time
from datetime import datetime, timedelta
import requests

# ቀጥታ የተቀመጡ መረጃዎች (Secrets አያስፈልግም)
BOT_TOKEN = "9096343681:AAFseoBn3indTql1E95SYCcTvxtIAC1lJQY"
ADMIN_CHAT_ID = 8946406012

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
STATE_FILE = "state.json"

TOTAL_NUMBERS = 4000
LOCK_MINUTES = 20
CYCLE_HOURS = 5

CARS = {
    "hayrufe": {
        "name": "hayrufe",
        "price": 3500,
        "photo": "https://i.ibb.co/svgz2Pt8/IMG-20261229-075821-973.jpg",
    },
    "byd_seal06": {
        "name": "c line 06 byd",
        "price": 3500,
        "photo": "https://i.ibb.co/KjrcFynM/IMG-20261229-075826-364.jpg",
    },
    "leopard8": {
        "name": "Leopard 8",
        "price": 8000,
        "photo": "https://i.ibb.co/HLhNb922/IMG-20261229-075829-720.jpg",
    },
}

PAYMENT_INFO = (
    "የክፍያ መረጃ:\n"
    "✅ የእውነት ስም - Getachew fekadu jrata\n"
    "🏦 ባንክ: CBE (የኢትዮጵያ ንግድ ባንክ)\n"
    "💳 አካውንት: 1000829147452\n"
    "📞 ስልክ: 0993937032 (Getachew)"
)

LANG_TEXT = {
    "am": {
        "welcome": "👋 እንኳን ወደ ዕጣ መመዝገቢያ ቦት በደህና መጡ!\nለመቀጠል እባክዎ ቋንቋ ይምረጡ:-",
        "choose_car": "🎁 ሽልማትዎን ይምረጡ\nየቲኬት መረጃ እና የዕጣውን ቀን ለማየት መኪና ይምረጡ:-",
        "back": "⬅️ ተመለስ",
        "start_btn": "🔄 Start / መጀመሪያ",
        "choose_range": "የቁጥር ክልል ይምረጡ:-",
        "locked_msg": (
            "✅ ቁጥር {num} ለ20 ደቂቃ ተይዟል::\n\n"
            "🚗 መኪና: {car}\n"
            "💰 ዋጋ: {price:,} ብር\n\n"
            "ክፍያውን ከታች ባሉት አካውንቶች ያስተላልፉ፤ ከዚያም የክፍያ ደረሰኝ (Screenshot) ፎቶ እዚህ ይላኩ:-\n\n"
            "{payment}\n\n"
            "⚠️ ማሳሰቢያ: በ20 ደቂቃ ውስጥ ክፍያ ካልፈጸሙ ቁጥሩ ለሌላ ሰው ይለቀቃል::"
        ),
        "remind": "⏰ ማስታወሻ! የያዙት የዕጣ ቁጥር {num} እንዳያመልጥዎ ፈጥነው ክፍያ ይፈጽሙና ደረሰኝዎን ይላኩ!",
        "timeout": "❌ የቁጥር {num} ምዝገባ አልጸደቀም:: ⏱️ timeout",
        "taken": "🔴 ቁጥር {num} ተይዟል ወይም ተሽጧል። ሌላ አረንጓዴ (🟢) ቁጥር ይምረጡ።",
        "receipt_ok": "📩 ደረሰኝዎ ለአድሚን ተልኳል። እባክዎ እስኪረጋገጥ ይጠብቁ።",
    },
    "en": {
        "welcome": "👋 Welcome to the Lottery Registration Bot!\nPlease choose a language:-",
        "choose_car": "🎁 Choose your prize\nSelect a car to view ticket info:-",
        "back": "⬅️ Back",
        "start_btn": "🔄 Start / መጀመሪያ",
        "choose_range": "Choose a number range:-",
        "locked_msg": (
            "✅ Number {num} is locked for 20 minutes.\n\n"
            "🚗 Car: {car}\n"
            "💰 Price: {price:,} ETB\n\n"
            "Send payment and upload your screenshot receipt here:\n\n"
            "{payment}\n\n"
            "⚠️ Note: Unpaid numbers are released after 20 minutes."
        ),
        "remind": "⏰ Reminder! Complete payment for number {num} and send your receipt before timeout!",
        "timeout": "❌ Reservation for number {num} expired. ⏱️ timeout",
        "taken": "🔴 Number {num} is already locked or sold. Choose another green (🟢) number.",
        "receipt_ok": "📩 Receipt sent to admin. Please wait for approval.",
    },
    "om": {
        "welcome": "👋 Baga nagaan dhuftan gara boota galmee carraa!\nAfaan filadhaa:-",
        "choose_car": "🎁 Badhaasa keessan filadhaa\nKonkolaataa filadhaa:-",
        "back": "⬅️ Duubatti",
        "start_btn": "🔄 Start / መጀመሪያ",
        "choose_range": "Daangaa lakkoofsaa filadhaa:-",
        "locked_msg": (
            "✅ Lakkoofsi {num} daqiiqaa 20f qabameera.\n\n"
            "🚗 Konkolaataa: {car}\n"
            "💰 Gatii: {price:,} Birr\n\n"
            "Kaffaltii erga raawwattan booda nagahee (screenshot) ergaa:\n\n"
            "{payment}"
        ),
        "remind": "⏰ Yaadachiisa! Lakkoofsa {num}f kaffaltii fi nagahee dafaa ergaa!",
        "timeout": "❌ Galmeen lakkoofsa {num} yeroon irra darbeera. ⏱️ timeout",
        "taken": "🔴 Lakkoofsi {num} qabameera. Kan biraa filadhaa.",
        "receipt_ok": "📩 Nagaheen keessan adminitti ergameera.",
    },
}


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {}
    data.setdefault("locks", {})        # "car:num" -> {"user_id": str, "chat_id": int, "expires": iso, "reminded": [5,10,15]}
    data.setdefault("sold", {})         # "car:num" -> user_id
    data.setdefault("user_state", {})   # user_id -> {"lang": "am", "step": "lang|car|range|grid|receipt", "car": "", "range_start": 0, "num": None}
    return data


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def tg(method, payload):
    try:
        r = requests.post(f"{API_URL}/{method}", json=payload, timeout=30)
        return r.json()
    except Exception as e:
        print("TG error:", e)
        return None


def send_msg(chat_id, text, reply_markup=None):
    p = {"chat_id": chat_id, "text": text}
    if reply_markup:
        p["reply_markup"] = reply_markup
    return tg("sendMessage", p)


def send_photo(chat_id, photo, caption, reply_markup=None):
    p = {"chat_id": chat_id, "photo": photo, "caption": caption}
    if reply_markup:
        p["reply_markup"] = reply_markup
    return tg("sendPhoto", p)


def answer_cb(cb_id, text, show_alert=False):
    tg("answerCallbackQuery", {"callback_query_id": cb_id, "text": text, "show_alert": show_alert})


def get_lang(state, user_id):
    return state["user_state"].get(user_id, {}).get("lang", "am")


def lang_keyboard():
    return {
        "keyboard": [
            [{"text": "🇪🇹 አማርኛ"}, {"text": "🇬🇧 English"}],
            [{"text": "🇪🇹 Afaan Oromo"}],
        ],
        "resize_keyboard": True,
    }


def car_keyboard(lang):
    t = LANG_TEXT[lang]
    return {
        "keyboard": [
            [{"text": "🚗 hayrufe"}],
            [{"text": "🚗 c line 06 byd"}],
            [{"text": "🚗 Leopard 8"}],
            [{"text": t["back"]}],
        ],
        "resize_keyboard": True,
    }


def range_keyboard(lang):
    t = LANG_TEXT[lang]
    rows = []
    for start in range(0, TOTAL_NUMBERS, 200):
        r1 = f"{start}-{start+99}"
        r2 = f"{start+100}-{start+199}"
        rows.append([{"text": r1}, {"text": r2}])
    rows.append([{"text": t["back"]}, {"text": t["start_btn"]}])
    return {"keyboard": rows, "resize_keyboard": True}


def build_grid_inline(car_key, start_num, state):
    # በአንድ መልዕክት 50 ቁጥሮች (10 ረድፍ x 5 ዓምድ) የTelegram ገደብ እንዳይነካ
    end_num = min(start_num + 50, TOTAL_NUMBERS)
    rows = []
    row = []
    for n in range(start_num, end_num):
        key = f"{car_key}:{n}"
        if key in state["sold"]:
            icon = "🔴"
        elif key in state["locks"]:
            icon = "🔴"
        else:
            icon = "🟢"
        row.append({"text": f"{icon} {n}", "callback_data": f"pick:{car_key}:{n}"})
        if len(row) == 5:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    nav = []
    if start_num > 0:
        prev_s = max(0, start_num - 50)
        nav.append({"text": f"⬅️ {prev_s}-{prev_s+49}", "callback_data": f"page:{car_key}:{prev_s}"})
    if end_num < TOTAL_NUMBERS:
        nav.append({"text": f"{end_num}-{min(end_num+49, TOTAL_NUMBERS-1)} ➡️", "callback_data": f"page:{car_key}:{end_num}"})
    if nav:
        rows.append(nav)
    return {"inline_keyboard": rows}


def send_registry_and_ranges(chat_id, car_key, state, start_range=0):
    lang = get_lang(state, str(chat_id))
    t = LANG_TEXT[lang]
    car = CARS[car_key]

    taken = 0
    for n in range(TOTAL_NUMBERS):
        k = f"{car_key}:{n}"
        if k in state["sold"] or k in state["locks"]:
            taken += 1
    available = TOTAL_NUMBERS - taken

    caption = (
        f"🎟️ የዕጣ መዝገብ\n\n"
        f"🟢 ያልተያዙ: {available:,}\n"
        f"🔴 የተያዙ: {taken:,}\n\n"
        f"{t['choose_range']}"
    )
    send_photo(chat_id, car["photo"], caption, range_keyboard(lang))
    send_msg(
        chat_id,
        f"📋 {car['name']} ({car['price']:,} ብር) — ቁጥር ይምረጡ ({start_range}-{min(start_range+49, TOTAL_NUMBERS-1)}):",
        build_grid_inline(car_key, start_range, state),
    )


def process_locks_and_reminders(state):
    now = datetime.utcnow()
    expired_keys = []

    for key, info in list(state["locks"].items()):
        exp = datetime.fromisoformat(info["expires"])
        rem_mins = (exp - now).total_seconds() / 60.0
        elapsed_mins = LOCK_MINUTES - rem_mins
        car_key, num_str = key.split(":")
        lang = get_lang(state, info["user_id"])
        t = LANG_TEXT[lang]

        if rem_mins <= 0:
            expired_keys.append(key)
            send_msg(info["chat_id"], t["timeout"].format(num=num_str))
            continue

        reminded = set(info.get("reminded", []))
        for milestone in (5, 10, 15):
            if elapsed_mins >= milestone and milestone not in reminded:
                send_msg(info["chat_id"], t["remind"].format(num=num_str))
                reminded.add(milestone)
        info["reminded"] = sorted(reminded)

    for k in expired_keys:
        del state["locks"][k]


def handle_update(upd, state):
    process_locks_and_reminders(state)

    if "callback_query" in upd:
        cb = upd["callback_query"]
        cb_id = cb["id"]
        user_id = str(cb["from"]["id"])
        chat_id = cb["message"]["chat"]["id"]
        data = cb.get("data", "")
        lang = get_lang(state, user_id)
        t = LANG_TEXT[lang]

        if data.startswith("page:"):
            _, car_key, start_s = data.split(":")
            start_n = int(start_s)
            tg(
                "editMessageReplyMarkup",
                {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "reply_markup": build_grid_inline(car_key, start_n, state),
                },
            )
            answer_cb(cb_id, f"{start_n}-{min(start_n+49, TOTAL_NUMBERS-1)}")
            return

        if data.startswith("pick:"):
            _, car_key, num_str = data.split(":")
            num = int(num_str)
            key = f"{car_key}:{num}"

            if key in state["sold"] or key in state["locks"]:
                answer_cb(cb_id, t["taken"].format(num=num), show_alert=True)
                return

            expiry = (datetime.utcnow() + timedelta(minutes=LOCK_MINUTES)).isoformat()
            state["locks"][key] = {
                "user_id": user_id,
                "chat_id": chat_id,
                "expires": expiry,
                "reminded": [],
            }
            us = state["user_state"].setdefault(user_id, {"lang": lang})
            us.update({"step": "receipt", "car": car_key, "num": num})

            car = CARS[car_key]
            answer_cb(cb_id, f"✅ {num}")
            send_msg(
                chat_id,
                t["locked_msg"].format(
                    num=num,
                    car=car["name"],
                    price=car["price"],
                    payment=PAYMENT_INFO,
                ),
            )
            return

    if "message" not in upd:
        return

    msg = upd["message"]
    user_id = str(msg["from"]["id"])
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    us = state["user_state"].setdefault(user_id, {"lang": "am", "step": "lang"})
    lang = us.get("lang", "am")
    t = LANG_TEXT[lang]

    if text in ("/start", t["start_btn"], "🔄 Start / መጀመሪያ"):
        us["step"] = "lang"
        send_msg(chat_id, LANG_TEXT["am"]["welcome"], lang_keyboard())
        return

    if text in ("🇪🇹 አማርኛ", "🇬🇧 English", "🇪🇹 Afaan Oromo"):
        lang_map = {"🇪🇹 አማርኛ": "am", "🇬🇧 English": "en", "🇪🇹 Afaan Oromo": "om"}
        lang = lang_map[text]
        us["lang"] = lang
        us["step"] = "car"
        send_msg(chat_id, LANG_TEXT[lang]["choose_car"], car_keyboard(lang))
        return

    if text == t["back"] or text in ("⬅️ ተመለስ", "⬅️ Back", "⬅️ Duubatti"):
        if us.get("step") == "range":
            us["step"] = "car"
            send_msg(chat_id, t["choose_car"], car_keyboard(lang))
        else:
            us["step"] = "lang"
            send_msg(chat_id, LANG_TEXT["am"]["welcome"], lang_keyboard())
        return

    car_text_map = {
        "🚗 hayrufe": "hayrufe",
        "🚗 c line 06 byd": "byd_seal06",
        "🚗 Leopard 8": "leopard8",
    }
    if text in car_text_map:
        car_key = car_text_map[text]
        us["car"] = car_key
        us["step"] = "range"
        send_registry_and_ranges(chat_id, car_key, state, 0)
        return

    if "-" in text and text.replace("-", "").isdigit():
        parts = text.split("-")
        if len(parts) == 2:
            start_n = int(parts[0])
            if 0 <= start_n < TOTAL_NUMBERS:
                car_key = us.get("car", "leopard8")
                send_msg(
                    chat_id,
                    f"📋 {CARS[car_key]['name']} — {start_n}-{min(start_n+49, TOTAL_NUMBERS-1)}:",
                    build_grid_inline(car_key, start_n, state),
                )
                return

    if "photo" in msg:
        car_key = us.get("car")
        num = us.get("num")
        if not car_key or num is None:
            send_msg(chat_id, "መጀመሪያ መኪና እና አረንጓዴ (🟢) ቁጥር ይምረጡ።", car_keyboard(lang))
            return
        file_id = msg["photo"][-1]["file_id"]
        tg(
            "sendPhoto",
            {
                "chat_id": ADMIN_CHAT_ID,
                "photo": file_id,
                "caption": (
                    "🧾 አዲስ የክፍያ ደረሰኝ!\n"
                    f"👤 ተጠቃሚ ID: {user_id}\n"
                    f"🚗 መኪና: {CARS[car_key]['name']} ({CARS[car_key]['price']:,} ብር)\n"
                    f"🎟️ ቁጥር: {num}\n"
                    f"✅ ለማጽደቅ: /approve {car_key} {num} {user_id}"
                ),
            },
        )
        send_msg(chat_id, t["receipt_ok"])
        return

    if str(chat_id) == str(ADMIN_CHAT_ID) and text.startswith("/approve "):
        parts = text.split()
        if len(parts) == 4:
            _, car_key, num_str, target_user = parts
            key = f"{car_key}:{num_str}"
            lock_info = state["locks"].pop(key, None)
            state["sold"][key] = target_user
            send_msg(chat_id, f"✅ ጸድቋል: {key} ለተጠቃሚ {target_user}")
            target_chat = lock_info["chat_id"] if lock_info else int(target_user)
            send_msg(target_chat, f"🎉 ክፍያዎ ተረጋግጧል! ቁጥር {num_str} ({CARS.get(car_key, {}).get('name', car_key)}) የእርስዎ ሆኗል።")


def run():
    state = load_state()
    offset = 0
    end_time = time.time() + (CYCLE_HOURS * 3600) - 120
    tg("deleteWebhook", {"drop_pending_updates": False})

    while time.time() < end_time:
        process_locks_and_reminders(state)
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
