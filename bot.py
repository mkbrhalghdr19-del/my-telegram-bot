
import os
import asyncio
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "اهلاً بك في بوت التحميل 📥\n"
        "أرسل رابط تيك توك أو يوتيوب أو إنستغرام."
    )

def download_video(url, folder):
    options = {
        "format": "best",
        "outtmpl": str(Path(folder) / "%(id)s.%(ext)s"),
        "quiet": True,
        "noplaylist": True,
        "socket_timeout": 30,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    files = list(Path(folder).glob("*"))
    return files[0] if files else None

async def download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    host = (urlparse(url).hostname or "").lower()

    allowed = (
        "youtube.com", "youtu.be",
        "tiktok.com", "instagram.com"
    )

    if not any(host == d or host.endswith("." + d) for d in allowed):
        await update.message.reply_text("أرسل رابط من المواقع المدعومة فقط.")
        return

    msg = await update.message.reply_text("⏳ جاري التحميل...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            file = await asyncio.to_thread(download_video, url, folder)

            if not file or not file.exists():
                raise Exception("لم يتم العثور على الفيديو")

            if file.stat().st_size > 49 * 1024 * 1024:
                await msg.edit_text("حجم الفيديو أكبر من الحد المسموح.")
                return

            with file.open("rb") as video:
                await update.message.reply_video(
                    video=video,
                    caption="تم التحميل بنجاح ✅"
                )

        await msg.delete()

    except Exception:
        await msg.edit_text("تعذر التحميل. جرّب رابطاً آخر.")

def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير موجود")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download))
    app.run_polling()

if __name__ == "__main__":
    main()
