import sqlite3
import requests
import telebot
import time
from telebot import types

BOT_TOKEN = "8811948718:AAGHcgdmjPP9789n99-Lf21qMjRFw8wdXVQ" # ЖАҢА
API_KEY = "7d2810d221d86fd2b1c5ff79e4a85c69"
API_URL = "https://topsmm.uz/api/v2"
KASPI = "77471164091"
ADMIN_ID = 5452218871
CHANNEL = "@alibiznezmen"
MARKUP = 1.30

bot = telebot.TeleBot(BOT_TOKEN)

conn = sqlite3.connect('users.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS users
             (id INTEGER PRIMARY KEY, balance REAL, ref_by INTEGER, ref_count INTEGER, level TEXT, last_bonus INTEGER, banned INTEGER, spent REAL)''')
c.execute('''CREATE TABLE IF NOT EXISTS orders
             (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service INTEGER, link TEXT, quantity INTEGER, status TEXT, created_at INTEGER)''')
c.execute('''CREATE TABLE IF NOT EXISTS numbers
             (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, service_id INTEGER, number TEXT, code TEXT, status TEXT, created_at INTEGER)''')
conn.commit()

def check_sub(user_id):
    try:
        status = bot.get_chat_member(CHANNEL, user_id).status
        return status in ['member', 'administrator', 'creator']
    except: return False

def topsmm(action, **kwargs):
    params = {"key": API_KEY, "action": action}
    params.update(kwargs)
    try: return requests.post(API_URL, data=params, timeout=15).json()
    except: return {"error": "API өшік"}

def get_user(user_id):
    c.execute("SELECT * FROM users WHERE id=?", (user_id,))
    return c.fetchone()

def add_user(user_id, ref_by=None):
    if not get_user(user_id):
        c.execute("INSERT INTO users VALUES (?,?,?,?,?,?,?,?)", (user_id, 0, ref_by, 0, "Standart", 0, 0, 0))
        if ref_by and str(ref_by)!= str(user_id) and get_user(ref_by):
            c.execute("UPDATE users SET balance=balance+20, ref_count=ref_count+1 WHERE id=?", (ref_by,))
            try: bot.send_message(ref_by, "🤝 +20₸ Реф бонус келді!")
            except: pass
        conn.commit()

def update_level(user_id):
    user = get_user(user_id)
    spent = user[7]
    level = "Standart"
    if spent >= 5000: level = "Gold"
    elif spent >= 1000: level = "VIP"
    c.execute("UPDATE users SET level=? WHERE id=?", (level, user_id))
    conn.commit()

def main_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(types.KeyboardButton("💰 Баланс"), types.KeyboardButton("🔥 Накрутка алу"))
    kb.row(types.KeyboardButton("📱 Номер алу"), types.KeyboardButton("📦 Менің тапсырыстарым"))
    kb.row(types.KeyboardButton("💳 Баланс толтыру"), types.KeyboardButton("🤝 Достар"))
    return kb

@bot.message_handler(commands=['start'])
def start(message):
    if get_user(message.from_user.id):
        if get_user(message.from_user.id)[6]==1:
            return bot.send_message(message.chat.id, "🚫 Сіз бандалғансыз")
    if not check_sub(message.from_user.id):
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("📢 Каналға жазылу", url=f"https://t.me/{CHANNEL[1:]}"))
        kb.add(types.InlineKeyboardButton("✅ Тексеру", callback_data="check_sub"))
        return bot.send_message(message.chat.id, "❗ Ботты қолдану үшін @alibiznezmen каналына міндетті жазыл", reply_markup=kb)
    ref = message.text.split()[1] if len(message.text.split()) > 1 else None
    add_user(message.from_user.id, ref)
    bot.send_message(message.chat.id, f"<b>Сәлем {message.from_user.first_name}!</b>\n<i>TikTok + Telegram + Номер</i>\n\nТөмендегі менюді қолдан", parse_mode="HTML", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda call: call.data=="check_sub")
def check(call):
    if check_sub(call.from_user.id):
        bot.delete_message(call.message.chat.id, call.message.id)
        start(call.message)
    else: bot.answer_callback_query(call.id, "Алдымен жазыл!")

@bot.message_handler(func=lambda m: m.text=="💰 Баланс")
def balance(message):
    user = get_user(message.from_user.id)
    bot.send_message(message.chat.id, f"<b>💰 Сенің профилің</b>\n\n<b>Баланс:</b> {round(user[1],2)} ₸\n<b>Деңгей:</b> {user[4]}\n<b>Жұмсаған:</b> {round(user[7],2)} ₸", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text=="🔥 Накрутка алу")
def order(message):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🎵 TikTok", callback_data="cat_tiktok"))
    kb.add(types.InlineKeyboardButton("📢 Telegram", callback_data="cat_telegram"))
    kb.add(types.InlineKeyboardButton("📷 Instagram", callback_data="cat_instagram"))
    kb.add(types.InlineKeyboardButton("▶️ YouTube", callback_data="cat_youtube"))
    bot.send_message(message.chat.id, "<b>🔥 Платформа таңда:</b>", parse_mode="HTML", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text=="📱 Номер алу")
def buy_number(message):
    bot.send_message(message.chat.id, "⏳ Номерлер жүктеліп жатыр...")
    services = topsmm("services")
    kb = types.InlineKeyboardMarkup()
    count = 0
    for s in services:
        if count >= 15: break
        name = s['name'].lower()
        category = s['category'].lower()
        if any(x in name for x in ["premium", "obuna", "subscription", "жазылу", "followers"]):
            continue
        if any(x in name or x in category for x in ["sms", "otp", "activation", "номер", "number"]):
            price = round(float(s['rate']) * MARKUP, 2)
            kb.add(types.InlineKeyboardButton(f"{s['name'][:30]} - {price}₸", callback_data=f"num_{s['service']}"))
            count += 1
    if count == 0:
        return bot.send_message(message.chat.id, "❌ Қазір SMS номер жоқ")
    kb.add(types.InlineKeyboardButton("⬅️ Артқа", callback_data="back_menu"))
    bot.send_message(message.chat.id, "<b>📱 Номер таңда:</b>", parse_mode="HTML", reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data.startswith("num_"))
def buy_num(call):
    service_id = call.data.split("_")[1]
    user = get_user(call.from_user.id)
    services = topsmm("services")
    service = [s for s in services if s['service']==service_id][0]
    price = round(float(service['rate']) * MARKUP, 2)
    if user[1] < price: return bot.send_message(call.message.chat.id, f"❌ Баланс жетпейді\nКерек: {price}₸")
    res = topsmm("add", service=service_id, quantity=1)
    if 'order' in res:
        c.execute("UPDATE users SET balance=balance-?, spent=spent+? WHERE id=?", (price, price, call.from_user.id))
        c.execute("INSERT INTO numbers VALUES (NULL,?,?,?,?,?,?)", (call.from_user.id, service_id, res['number'], res.get('sms','Күтуде'), 'active', time.time()))
        conn.commit()
        update_level(call.from_user.id)
        bot.send_message(call.message.chat.id, f"✅ Номер сатып алынды!\n<b>Номер:</b> <code>{res['number']}</code>\n<b>Код:</b> <code>{res.get('sms','Күтеміз')}</code>\n<b>Сома:</b> {price}₸", parse_mode="HTML")
    else:
        bot.send_message(call.message.chat.id, "❌ Номер жоқ. Басқасын таңда")

@bot.callback_query_handler(func=lambda call: call.data.startswith("cat_"))
def cat(call):
    platform = call.data.split("_")[1]
    services = topsmm("services")
    filtered = [s for s in services if platform.lower() in s['name'].lower()]
    filtered.sort(key=lambda x: float(x['rate']))
    filtered = filtered[:8]
    if not filtered:
        return bot.send_message(call.message.chat.id, f"❌ {platform} бойынша қызмет табылмады")
    kb = types.InlineKeyboardMarkup()
    for s in filtered:
        price = round(float(s['rate']) * MARKUP, 2)
        kb.add(types.InlineKeyboardButton(f"{s['name'][:35]} - {price}₸/1000", callback_data=f"buy_{s['service']}"))
    kb.add(types.InlineKeyboardButton("⬅️ Артқа", callback_data="back"))
    bot.edit_message_text(f"<b>{platform.capitalize()}</b>\nЕң арзан 8 қызмет:", call.message.chat.id, call.message_id, parse_mode="HTML", reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data=="back")
def back(call):
    order(call.message)

@bot.callback_query_handler(func=lambda call: call.data=="back_menu")
def back_menu(call):
    bot.delete_message(call.message.chat.id, call.message_id)

@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def buy(call):
    service_id = call.data.split("_")[1]
    msg = bot.send_message(call.message.chat.id, "🔗 Сілтеме жібер:")
    bot.register_next_step_handler(msg, lambda m: get_link(m, service_id))

def get_link(message, service_id):
    link = message.text
    msg = bot.send_message(message.chat.id, "🔢 Санын жаз:")
    bot.register_next_step_handler(msg, lambda m: create_order(m, service_id, link))

def create_order(message, service_id, link):
    user = get_user(message.from_user.id)
    try: qty = int(message.text)
    except: return bot.send_message(message.chat.id, "❌ Санды дұрыс жаз")
    services = topsmm("services")
    service = [s for s in services if s['service']==service_id][0]
    price_site = float(service['rate'])
    price_client = round(price_site * MARKUP, 2)
    total_price = round(price_client * qty / 1000, 2)
    if user[1] < total_price: return bot.send_message(message.chat.id, f"❌ Баланс жетпейді\nКерек: {total_price}₸")
    c.execute("UPDATE users SET balance=balance-?, spent=spent+? WHERE id=?", (total_price, total_price, message.from_user.id))
    res = topsmm("add", service=service_id, link=link, quantity=qty)
    c.execute("INSERT INTO orders VALUES (NULL,?,?,?,?,?,?)", (message.from_user.id, service_id, link, qty, res['status'], time.time()))
    conn.commit()
    update_level(message.from_user.id)
    bot.send_message(message.chat.id, f"✅ Тапсырыс қабылданды!\n<b>ID:</b> {res['order']}\n<b>Сома:</b> {total_price}₸", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text=="📦 Менің тапсырыстарым")
def my_orders(message):
    c.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (message.from_user.id,))
    orders = c.fetchall()
    if not orders: return bot.send_message(message.chat.id, "Сенде тапсырыс жоқ")
    text = "<b>📦 Соңғы 5 тапсырыс:</b>\n\n"
    for o in orders:
        status = topsmm("status", order=o[0])
        text += f"<b>ID:</b> {o[0]}\n<b>Статус:</b> {status.get('status','Күтуде')}\n<b>Саны:</b> {o[4]}\n\n"
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text=="🤝 Достар")
def ref(message):
    user = get_user(message.from_user.id)
    link = f"https://t.me/{bot.get_me().username}?start={message.from_user.id}"
    bot.send_message(message.chat.id, f"<b>🤝 Реф бағдарлама</b>\nӘр адам: +20₸\nШақырдың: {user[3]}\n\n<code>{link}</code>", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text=="💳 Баланс толтыру")
def topup(message):
    bot.send_message(message.chat.id, f"<b>Каспи:</b> <code>{KASPI}</code>\nАлушы: <b>АББОС П</b>\nЧек скрин + 'чек' деп жаз", parse_mode="HTML")

@bot.message_handler(content_types=['photo'])
def check(message):
    if message.caption and "чек" in message.caption.lower():
        kb = types.InlineKeyboardMarkup()
        kb.row(types.InlineKeyboardButton("✅ 100₸", callback_data=f"pay_{message.from_user.id}_100"), types.InlineKeyboardButton("✅ 500₸", callback_data=f"pay_{message.from_user.id}_500"))
        kb.row(types.InlineKeyboardButton("✅ 1000₸", callback_data=f"pay_{message.from_user.id}_1000"))
        bot.forward_message(ADMIN_ID, message.chat.id, message.message_id)
        bot.send_message(ADMIN_ID, f"Жаңа чек! ID:{message.from_user.id}", reply_markup=kb)

@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_"))
def pay(call):
    _, uid, amount = call.data.split("_")
    c.execute("UPDATE users SET balance=balance+? WHERE id=?", (float(amount), uid))
    conn.commit()
    bot.send_message(uid, f"✅ Балансыңа {amount}₸ түсті")
    bot.edit_message_reply_markup(ADMIN_ID, call.message_id, reply_markup=None)

@bot.message_handler(commands=['admin'])
def admin(message):
    if message.from_user.id!=ADMIN_ID: return
    c.execute("SELECT COUNT(*) FROM users")
    total = c.fetchone()[0]
    bot.send_message(message.chat.id, f"<b>👑 Админ панель</b>\n👥 {total} адам", parse_mode="HTML")

print("Bot is running...")
bot.infinity_polling(timeout=10, long_polling_timeout=5)
