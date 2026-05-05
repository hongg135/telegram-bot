from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes, CommandHandler, CallbackQueryHandler
import sqlite3
from datetime import datetime

TOKEN = "你的TOKEN"
ADMIN_ID = 你的ID

conn = sqlite3.connect("db.sqlite3", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS bookings (
id INTEGER PRIMARY KEY AUTOINCREMENT,
user_id INTEGER,
date TEXT,
tech TEXT,
time TEXT
)
""")
conn.commit()

TECHS = [f"技師{i}" for i in range(1, 11)]

def get_slots():
    return [f"{h}:00" for h in range(18,24)] + [f"{h}:00" for h in range(0,6)]

# ===== 智能客服 =====
async def auto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if "價格" in text:
        await update.message.reply_text("價格依服務不同，請私訊或來電詢問🙏")

    elif "地址" in text:
        await update.message.reply_text("📍地址：（填寫）")

    elif "預約" in text:
        keyboard = [[InlineKeyboardButton("開始預約", callback_data="start")]]
        await update.message.reply_text("點擊開始預約👇", reply_markup=InlineKeyboardMarkup(keyboard))

    else:
        await update.message.reply_text("請輸入：價格 / 地址 / 預約")

# ===== 開始預約 =====
async def start_booking(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    today = datetime.now().strftime("%Y-%m-%d")
    context.user_data["date"] = today

    keyboard = [[InlineKeyboardButton(t, callback_data=f"tech|{t}")] for t in TECHS]

    await q.edit_message_text("選擇技師", reply_markup=InlineKeyboardMarkup(keyboard))

# ===== 選技師 =====
async def choose_tech(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    tech = q.data.split("|")[1]
    context.user_data["tech"] = tech

    slots = get_slots()

    cursor.execute("SELECT time FROM bookings WHERE tech=?", (tech,))
    booked = [r[0] for r in cursor.fetchall()]
    free = [s for s in slots if s not in booked]

    keyboard = [[InlineKeyboardButton(s, callback_data=f"time|{s}")] for s in free]

    await q.edit_message_text("選時間", reply_markup=InlineKeyboardMarkup(keyboard))

# ===== 完成預約 =====
async def choose_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    time = q.data.split("|")[1]
    tech = context.user_data["tech"]
    user_id = q.from_user.id
    date = context.user_data["date"]

    cursor.execute("INSERT INTO bookings (user_id,date,tech,time) VALUES (?,?,?,?)",
                   (user_id, date, tech, time))
    conn.commit()

    await q.edit_message_text(f"✅ 預約成功\n{tech} {time}")

    await context.bot.send_message(ADMIN_ID, f"新預約：{tech} {time}")

# ===== 啟動 =====
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(MessageHandler(filters.TEXT, auto))
app.add_handler(CallbackQueryHandler(start_booking, pattern="start"))
app.add_handler(CallbackQueryHandler(choose_tech, pattern="tech"))
app.add_handler(CallbackQueryHandler(choose_time, pattern="time"))

print("running...")
app.run_polling()