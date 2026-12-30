import hashlib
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

# የእያንዳንዱ መኪና የተያዙ (🔴) ቁጥሮች (ከ4,000 ውስጥ)
INITIAL_TAKEN_BY_CAR = {
    "howo_tx": 2892,     # 🔴 2,892 | 🟢 1,108
    "leopard8": 2740,    # 🔴 2,740 | 🟢 1,260
    "hayrufe": 2120,     # 🔴 2,120 | 🟢 1,880
    "byd_seal06": 2850,  # 🔴 2,850 | 🟢 1,150
}

# ቅደም ተከተል — HOWO TX Sino truck መጀመሪያ ላይ ይመጣል
CARS = {
    "howo_tx": {
        "name": "HOWO TX Sino truck",
        "price": 9000,
        "photo": "https://i.ibb.co/k2fCFpzR/Howo-TX-371-6-4-Dump-Truck.webp",
    },
    "leopard8": {
        "name": "Leopard 8",
        "price": 8000,
        "photo": "https://i.ibb.co/HLhNb922/IMG-20261229-075829-720.jpg",
    },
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
}

PAYMENT_INFO = (
    "የክፍያ መረጃ:\n"
    "🏦 ባንክ: CBE (የኢትዮጵያ ንግድ ባንክ)\n"
    "💳 አካውንት ቁጥር: 1000829147452\n"
    "👤 ስም: Getachew fekadu jrata\n"
    "📞 ስልክ: 0993937032 (Getachew)"
)

LANG_TEXT = {
    "am": {
        "welcome": (
            "✨ እንኳን ወደ ጌቾ (ጌታቸው ፍቃዱ ጅርታ) የመኪና ዕጣና ዕቁብ መቁረጫ ቦት በሰላም መጡ! 🚗🎉\n\n"
            "የህልምዎን መኪና በቀላሉ እና በታማኝነት እዚህው ይቁረጡ — HOWO TX Sino truck "
            "ጨምሮ ሌሎች ምርጥ መኪኖች ተዘጋጅተዋል።\n\n"
            "👇 ለመቀጠል እባክዎ የሚመችዎትን ቋንቋ ይምረጡ:-"
        ),
        "choose_car": "🎁 ሽልማትዎን ይምረጡ — ከታች ያሉትን መኪናዎች እና ፎቶዎች ተመልክተው ይምረጡ:-",
        "select_car_btn": "🚗 {name} ({price:,} ብር) — ምረጥ",
        "back_lang": "⬅️ ቋንቋ ቀይር",
        "back_car": "⬅️ መኪና ቀይር",
        "start_btn": "🔄 Start / መጀመሪያ",
        "choose_range": "የቁጥር ክልል ይምረጡ:-",
        "locked_msg": (
            "✅ ቁጥር {num} ለ20 ደቂቃ ተይዟል::\n\n"
            "🚗 መኪና: {car}\n"
            "💰 ዋጋ: {price:,} ብር\n\n"
            "ክፍያውን ከታች ባለው አካውንት ያስተላልፉ፤ ከዚያም የክፍያ ደረሰኝ (Screenshot) ፎቶ እዚህ ይላኩ:-\n\n"
            "{payment}\n\n"
            "⚠️ ማሳሰቢያ: በ20 ደቂቃ ውስጥ ክፍያ ካልፈጸሙ ቁጥሩ ለሌላ ሰው ይለቀቃል::"
        ),
        "remind": "⏰ ማስታወሻ! የያዙት የዕጣ ቁጥር {num} እንዳያመልጥዎ ፈጥነው ክፍያ ይፈጽሙና ደረሰኝዎን ይላኩ!",
        "timeout": "❌ የቁጥር {num} ምዝገባ አልጸደቀም:: ⏱️ timeout",
        "taken": "🔴 ቁጥር {num} ተይዟል ወይም ተሽጧል። ሌላ አረንጓዴ (🟢) ቁጥር ይምረጡ።",
        "receipt_ok": "📩 ደረሰኝዎ ለአድሚን ተልኳል። እባክዎ እስኪረጋገጥ ይጠብቁ።",
    },
    "en": {
        "welcome": (
            "✨ Welcome to Gecho (Getachew Fikadu Jrata) Car Lottery & Equb Bot! 🚗🎉\n\n"
            "Reserve your dream car easily — including HOWO TX Sino truck.\n\n"
            "👇 Please choose your language to continue:-"
        ),
        "choose_car": "🎁 Choose your prize — view the cars and photos below and select:-",
        "select_car_btn": "🚗 {name} ({price:,} ETB) — Select",
        "back_lang": "⬅️ Change Language",
        "back_car": "⬅️ Change Car",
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
        "welcome": (
            "✨ Baga nagaan dhuftan gara boota carraa fi iqubii konkolaataa Gechoo (Getachew Fikadu Jrata)! 🚗🎉\n\n"
            "Konkolaataa abjuu keessanii — HOWO TX Sino truck dabalatee salphaatti qabadhaa.\n\n"
            "👇 Itti fufuuf afaan keessan filadhaa:-"
        ),
        "choose_car": "🎁 Badhaasa keessan filadhaa — suuraa fi maqaa ilaalaatii filadhaa:-",
        "select_car_btn": "🚗 {name} ({price:,} Birr) — Filadhu",
        "back_lang": "⬅️ Afaan jijjiiri",
        "back_car": "⬅️ Konkolaataa jijjiiri",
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


def generate_initial_sold(car_key, count):
    count = max(0, min(count, TOTAL_NUMBERS))
    scored = []
    for n in range(TOTAL_NUMBERS):
        digest = hashlib.sha256(f"{car_key}:{n}:seed_v3".encode("utf-8")).hexdigest()
        scored.append((digest, n))
    scored.sort(key=lambda x: x[0])
    return {f"{car_key}:{n}": "seed" for _, n in scored[:count]}


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = {}

    data.setdefault("seed_version", "")
    data.setdefault("locks", {})
    data.setdefault("sold", {})
    data.setdefault("user_state", {})
    data.setdefault("pending_receipts", [])

    if data["seed_version"] != "v3":
        data["sold"] = {}
        data["locks"] = {}
        for car_key, count in INITIAL_TAKEN_BY_CAR.items():
            data["sold"].update(generate_initial_sold(car_key, count))
        data["seed_version"] = "v3"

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


def lang_inline_keyboard():
    return {
        "inline_keyboard": [
            [
                {"text": "🇪🇹 አማርኛ", "callback_data": "lang:am"},
                {"text": "🇬🇧 English", "callback_data": "lang:en"},
            ],
            [{"text": "🇪🇹 Afaan Oromo", "callback_data": "lang:om"}],
        ]
    }


def send_car_cards(chat_id, lang):
    t = LANG_TEXT[lang]
    send_msg(chat_id, t["choose_car"])
    for car_key, car in CARS.items():
        kb = {
            "inline_keyboard": [
                [
                    {
                        "text": t["select_car_btn"].format(name=car["name"], price=car["price"]),
                        "callback_data": f"car:{car_key}",
                    }
                ]
            ]
        }
        send_photo(chat_id, car["photo"], f"🚗 {car['name']} — {car['price']:,} ብር", kb)
    send_msg(
        chat_id,
        "⬆️ ከላይ ካሉት አንዱን ይምረጡ:",
        {
            "inline_keyboard": [
                [
                    {"text": t["back_lang"], "callback_data": "nav:lang"},
                    {"text": t["start_btn"], "callback_data": "nav:lang"},
                ]
            ]
        },
    )


def build_range_inline(car_key, lang):
    t = LANG_TEXT[lang]
    rows = []
    for start in range(0, TOTAL_NUMBERS, 200):
        r1 = f"{start}-{start+99}"
        r2 = f"{start+100}-{start+199}"
        rows.append(
            [
                {"text": r1, "callback_data": f"range:{car_key}:{start}"},
                {"text": r2, "callback_data": f"range:{car_key}:{start+100}"},
            ]
        )
    rows.append(
        [
            {"text": t["back_car"], "callback_data": "nav:cars"},
            {"text": t["start_btn"], "callback_data": "nav:lang"},
        ]
    )
    return {"inline_keyboard": rows}


def build_grid_inline(car_key, start_num, state, lang="am"):
    t = LANG_TEXT[lang]
    end_num = min(start_num + 50, TOTAL_NUMBERS)
    rows = []
    row = []
    for n in range(start_num, end_num):
        key = f"{car_key}:{n}"
        icon = "🔴" if (key in state["sold"] or key in state["locks"]) else "🟢"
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

    rows.append(
        [
            {"text": t["back_car"], "callback_data": "nav:cars"},
            {"text": t["start_btn"], "callback_data": "nav:lang"},
        ]
    )
    return {"inline_keyboard": rows}


def send_registry_and_ranges(chat_id, car_key, state, lang):
    t = LANG_TEXT[lang]
    car = CARS[car_key]

    taken = sum(
        1 for n in range(TOTAL_NUMBERS)
        if f"{car_key}:{n}" in state["sold"] or f"{car_key}:{n}" in state["locks"]
    )
    available = TOTAL_NUMBERS - taken

    caption = (
        f"🎟️ የዕጣ መዝገብ — {car['name']} ({car['price']:,} ብር)\n\n"
        f"🟢 ያልተያዙ: {available:,}\n"
        f"🔴 የተያዙ: {taken:,}\n\n"
        f"{t['choose_range']}"
    )
    send_photo(chat_id, car["photo"], caption, build_range_inline(car_key, lang))


def process_locks_and_reminders(state):
    now = datetime.utcnow()
    expired_keys = []

    for key, info in list(state["locks"].items()):
        exp = datetime.fromisoformat(info["expires"])
        rem_mins = (exp - now).total_seconds() / 60.0
        elapsed_mins = LOCK_MINUTES - rem_mins
        _, num_str = key.split(":")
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


def approve_entry(state, car_key, num_str, target_user, admin_chat_id):
    key = f"{car_key}:{num_str}"
    lock_info = state["locks"].pop(key, None)
    state["sold"][key] = str(target_user)
    state["pending_receipts"] = [
        p for p in state["pending_receipts"]
        if not (p["car_key"] == car_key and str(p["num"]) == str(num_str) and str(p["user_id"]) == str(target_user))
    ]
    car_name = CARS.get(car_key, {}).get("name", car_key)
    send_msg(admin_chat_id, f"✅ ጸድቋል: {car_name} ቁጥር {num_str} ለተጠቃሚ {target_user}")
    target_chat = lock_info["chat_id"] if lock_info else int(target_user)
    send_msg(target_chat, f"🎉 ክፍያዎ ተረጋግጧል! ቁጥር {num_str} ({car_name}) የእርስዎ ሆኗል።")


def handle_update(upd, state):
    process_locks_and_reminders(state)

    if "callback_query" in upd:
        cb = upd["callback_query"]
        cb_id = cb["id"]
        user_id = str(cb["from"]["id"])
        chat_id = cb["message"]["chat"]["id"]
        data = cb.get("data", "")
        us = state["user_state"].setdefault(user_id, {"lang": "am"})
        lang = us.get("lang", "am")
        t = LANG_TEXT[lang]

        if data.startswith("lang:"):
            lang = data.split(":")[1]
            us["lang"] = lang
            answer_cb(cb_id, "✅")
            send_car_cards(chat_id, lang)
            return

        if data == "nav:lang":
            answer_cb(cb_id, "🔄")
            send_msg(chat_id, LANG_TEXT["am"]["welcome"], lang_inline_keyboard())
            return

        if data == "nav:cars":
            answer_cb(cb_id, "🚗")
            send_car_cards(chat_id, lang)
            return

        if data.startswith("car:"):
            car_key = data.split(":")[1]
            us["car"] = car_key
            answer_cb(cb_id, CARS[car_key]["name"])
            send_registry_and_ranges(chat_id, car_key, state, lang)
            return

        if data.startswith("range:"):
            _, car_key, start_s = data.split(":")
            start_n = int(start_s)
            us["car"] = car_key
            answer_cb(cb_id, f"{start_n}-{start_n+99}")
            send_msg(
                chat_id,
                f"📋 {CARS[car_key]['name']} — {start_n}-{min(start_n+49, TOTAL_NUMBERS-1)}:",
                build_grid_inline(car_key, start_n, state, lang),
            )
            return

        if data.startswith("page:"):
            _, car_key, start_s = data.split(":")
            start_n = int(start_s)
            tg(
                "editMessageReplyMarkup",
                {
                    "chat_id": chat_id,
                    "message_id": cb["message"]["message_id"],
                    "reply_markup": build_grid_inline(car_key, start_n, state, lang),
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
            us.update({"car": car_key, "num": num})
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

        if str(chat_id) == str(ADMIN_CHAT_ID) and data.startswith("adm_app:"):
            _, car_key, num_str, target_user = data.split(":")
            answer_cb(cb_id, "✅ Approved")
            approve_entry(state, car_key, num_str, target_user, chat_id)
            return

        if str(chat_id) == str(ADMIN_CHAT_ID) and data.startswith("adm_rej:"):
            _, car_key, num_str, target_user = data.split(":")
            key = f"{car_key}:{num_str}"
            lock_info = state["locks"].pop(key, None)
            answer_cb(cb_id, "❌ Rejected")
            send_msg(chat_id, f"❌ ውድቅ ተደርጓል: {key} (ተጠቃሚ {target_user})")
            if lock_info:
                send_msg(lock_info["chat_id"], f"❌ የቁጥር {num_str} ደረሰኝ አልጸደቀም። ቁጥሩ ተለቋል።")
            return

    if "message" not in upd:
        return

    msg = upd["message"]
    user_id = str(msg["from"]["id"])
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    us = state["user_state"].setdefault(user_id, {"lang": "am"})
    lang = us.get("lang", "am")
    t = LANG_TEXT[lang]

    if text == "/start":
        send_msg(chat_id, LANG_TEXT["am"]["welcome"], lang_inline_keyboard())
        return

    if "photo" in msg:
        car_key = us.get("car")
        num = us.get("num")
        if not car_key or num is None:
            send_msg(chat_id, "መጀመሪያ መኪና እና አረንጓዴ (🟢) ቁጥር ይምረጡ።")
            send_car_cards(chat_id, lang)
            return

        entry = {"car_key": car_key, "num": num, "user_id": user_id, "chat_id": chat_id}
        state["pending_receipts"].append(entry)

        file_id = msg["photo"][-1]["file_id"]
        admin_kb = {
            "inline_keyboard": [
                [
                    {"text": "✅ አጽድቅ (Approve)", "callback_data": f"adm_app:{car_key}:{num}:{user_id}"},
                    {"text": "❌ ውድቅ አድርግ", "callback_data": f"adm_rej:{car_key}:{num}:{user_id}"},
                ]
            ]
        }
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
                    "ለማጽደቅ ከታች ያለውን አዝራር ይንኩ ወይም /approve ይበሉ።"
                ),
                "reply_markup": admin_kb,
            },
        )
        send_msg(chat_id, t["receipt_ok"])
        return

    if str(chat_id) == str(ADMIN_CHAT_ID) and text.startswith("/approve"):
        parts = text.split()
        if len(parts) == 4:
            _, car_key, num_str, target_user = parts
            approve_entry(state, car_key, num_str, target_user, chat_id)
        elif len(parts) == 1:
            if state["pending_receipts"]:
                last = state["pending_receipts"][-1]
                approve_entry(state, last["car_key"], last["num"], last["user_id"], chat_id)
            else:
                send_msg(chat_id, "የሚጠበቅ ደረሰኝ የለም።")
        return


def run():
    state = load_state()
    save_state(state)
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
