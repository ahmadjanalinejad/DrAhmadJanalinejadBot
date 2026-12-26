
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = os.getenv("BOT_TOKEN")
SECRETARY_ID = os.getenv("SECRETARY_CHAT_ID")

SERVICES = {
    "appointment": "درخواست دریافت نوبت",
    "consultation": "درخواست مشاوره پزشکی",
    "renewal": "درخواست تمدید دارو",
    "followup": "پیگیری درخواست",
    "secretary": "ارتباط با منشی",
}


def main_menu():
    keyboard = [
        [InlineKeyboardButton("📅 دریافت نوبت", callback_data="appointment")],
        [InlineKeyboardButton("🩺 مشاوره پزشکی", callback_data="consultation")],
        [InlineKeyboardButton("💊 درخواست تمدید دارو", callback_data="renewal")],
        [InlineKeyboardButton("📨 پیگیری درخواست", callback_data="followup")],
        [InlineKeyboardButton("👩‍💼 ارتباط با منشی", callback_data="secretary")],
    ]
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "سلام، به سامانه پزشکی دکتر احمد جانعلی‌نژاد خوش آمدید 🌿\n\n"
        "سلامتی شما، اولویت ماست.\n\n"
        "لطفاً خدمت موردنظر خود را انتخاب کنید:",
        reply_markup=main_menu(),
    )


async def choose_service(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    service = query.data
    context.user_data["service"] = service

    await query.message.reply_text(
        f"شما گزینه «{SERVICES[service]}» را انتخاب کردید.\n\n"
        "لطفاً درخواست خود را در یک پیام کوتاه بنویسید.\n"
        "منشی آن را دریافت و بررسی خواهد کرد.\n\n"
        "برای بازگشت به منو، دستور /start را بفرستید."
    )


async def receive_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("service"):
        await update.message.reply_text(
            "لطفاً ابتدا از منوی اصلی یک خدمت را انتخاب کنید.",
            reply_markup=main_menu(),
        )
        return

    if not SECRETARY_ID:
        await update.message.reply_text(
            "سامانه هنوز در حال راه‌اندازی است. لطفاً بعداً مراجعه کنید."
        )
        return

    user = update.effective_user
    service = context.user_data["service"]
    text = update.message.text or ""

    secretary_message = (
        "📩 درخواست جدید بیمار\n\n"
        f"خدمت: {SERVICES[service]}\n"
        f"نام: {user.full_name}\n"
        f"شناسه بیمار: {user.id}\n"
        f"نام کاربری: @{user.username or 'ندارد'}\n\n"
        f"متن درخواست:\n{text}\n\n"
        f"برای پاسخ:\n/reply {user.id} متن پاسخ"
    )

    try:
        await context.bot.send_message(
            chat_id=int(SECRETARY_ID),
            text=secretary_message,
        )
        await update.message.reply_text(
            "درخواست شما با موفقیت برای منشی ارسال شد. 🌿\n"
            "پس از بررسی، پاسخ از همین ربات برای شما ارسال می‌شود."
        )
        context.user_data.clear()
    except Exception:
        await update.message.reply_text(
            "ارسال درخواست انجام نشد. لطفاً کمی بعد دوباره تلاش کنید."
        )


async def reply_to_patient(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_user.id) != str(SECRETARY_ID):
        await update.message.reply_text("شما اجازه استفاده از این دستور را ندارید.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "روش پاسخ:\n/reply شناسه_بیمار متن پاسخ"
        )
        return

    try:
        patient_id = int(context.args[0])
        answer = " ".join(context.args[1:])

        await context.bot.send_message(
            chat_id=patient_id,
            text=f"📨 پاسخ منشی دکتر احمد جانعلی‌نژاد:\n\n{answer}",
        )
        await update.message.reply_text("پاسخ برای بیمار ارسال شد.")
    except Exception:
        await update.message.reply_text(
            "ارسال پاسخ ناموفق بود. شناسه بیمار را بررسی کنید."
        )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "درخواست فعلی لغو شد.",
        reply_markup=main_menu(),
    )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN تنظیم نشده است.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reply", reply_to_patient))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(choose_service))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_message))

    print("Medical Telegram bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
