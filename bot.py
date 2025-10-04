import os
import requests
import fitz
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")  # رابط Vercel مالك

BOOKS = {
    "اللغة العربيه الجزء الاول": {"pages": 136},
    "اللغة العربيه الجزء الثاني": {"pages": 136},
    "الرياضيات": {"pages": 196},
    "الاجتماعيات": {"pages": 140},
    "علم الاحياء": {"pages": 92},
    "الكيمياء": {"pages": 96},
    "الفيزياء": {"pages": 88},
    "اللغة الانكليزية(للكراس)": {"pages": 127},
    "اللغة الانكليزيه(الملون)": {"pages": 120},
    "الحاسوب": {"pages": 144},
    "التربيه الاسلاميه": {"pages": 120},
}

NOTES = {
    "ملزمه اسلاميه ثانى متوسط": {"pages": 68},
    "ملزمة العربي الجزء الاول": {"pages": 78},
    "ملزمة العربي الجزء الثاني": {"pages": 83},
    "ملزمة اللغة الانكليزية": {"pages": 128},
    "ملزمة الرياضيات": {"pages": 159},
    "ملزمة الكيمياء": {"pages": 59},
    "ملزمة الفيزياء": {"pages": 104},
    "ملزمة الاجتماعيات": {"pages": 68},
    "ملزمة الحاسوب": {"pages": 130},
}

PDF_URLS = {
    # ضيف هنا كل روابط الـ PDF مثل النسخة السابقة بالضبط
}

def build_main_menu():
    keyboard = [
        [InlineKeyboardButton("📚 كتب", callback_data="category:books"),
         InlineKeyboardButton("📝 ملازم", callback_data="category:notes")]
    ]
    return InlineKeyboardMarkup(keyboard)

def build_subject_keyboard(category="books"):
    if category == "books":
        items = list(BOOKS.keys())
        prefix = "book:"
    else:
        items = list(NOTES.keys())
        prefix = "note:"
    buttons = [InlineKeyboardButton(name, callback_data=prefix + name) for name in items]
    keyboard = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    keyboard.append([InlineKeyboardButton("↩️ رجوع", callback_data="category:main")])
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_markup = build_main_menu()
    await update.message.reply_text("🔰 اختر نوع المحتوى:", reply_markup=reply_markup)

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data == "category:books":
        await query.edit_message_text("📚 اختر كتابًا:", reply_markup=build_subject_keyboard("books"))
        return
    if data == "category:notes":
        await query.edit_message_text("📝 اختر ملزمة:", reply_markup=build_subject_keyboard("notes"))
        return
    if data == "category:main":
        await query.edit_message_text("🔰 اختر نوع المحتوى:", reply_markup=build_main_menu())
        return
    if data.startswith("book:") or data.startswith("note:"):
        kind, subject = data.split(":", 1)
        context.user_data["subject"] = subject
        context.user_data["subject_type"] = "book" if kind == "book" else "note"
        await query.edit_message_text(f"📖 اخترت: {subject}\n✍️ أرسل رقم الصفحة (Reply على هذه الرسالة):")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text == "بوت":
        return await start(update, context)
    if not update.message.reply_to_message:
        return
    if "subject" in context.user_data and text.isdigit():
        subject = context.user_data["subject"]
        subject_type = context.user_data.get("subject_type", "book")
        page = int(text)
        total_pages = BOOKS.get(subject, {}).get("pages") if subject_type == "book" else NOTES.get(subject, {}).get("pages")
        pdf_url = PDF_URLS.get(subject)
        if total_pages is None or pdf_url is None:
            await update.message.reply_text("⚠️ خطأ: الكتاب/الملزمة غير موجود.")
            return
        if 1 <= page <= total_pages:
            try:
                r = requests.get(pdf_url)
                pdf_safe_name = subject.replace(" ", "_")
                pdf_path = f"/tmp/{pdf_safe_name}.pdf"
                with open(pdf_path, "wb") as f:
                    f.write(r.content)
                doc = fitz.open(pdf_path)
                pix = doc[page-1].get_pixmap()
                image_path = f"/tmp/{pdf_safe_name}_p{page}.png"
                pix.save(image_path)
                doc.close()
                await update.message.reply_photo(
                    photo=open(image_path, "rb"),
                    caption=f"📖 {subject} - صفحة {page}\n📌 مطور: نهاد خالد نهاد"
                )
            except Exception as e:
                await update.message.reply_text(f"⚠️ خطأ أثناء فتح الصفحة: {e}")
        else:
            await update.message.reply_text(f"⚠️ الصفحة غير موجودة! عدد صفحات '{subject}' هو {total_pages}.")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    port = int(os.environ.get("PORT", 8080))
    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=TOKEN,
        webhook_url=f"{WEBHOOK_URL}/{TOKEN}"
    )

if __name__ == "__main__":
    main()
