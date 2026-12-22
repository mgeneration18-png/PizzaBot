"""Configure Telegram webhook after the API has been deployed."""
import asyncio
import os
from urllib.parse import urlparse

from aiogram import Bot
from main import configure_bot_commands
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
API_URL = os.getenv("PIZZABOT_API_URL", "").strip().rstrip("/")

if not BOT_TOKEN or not SECRET or not API_URL:
    raise SystemExit("Set BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET and PIZZABOT_API_URL in .env first.")
parsed = urlparse(API_URL)
if parsed.scheme != "https" or not parsed.netloc:
    raise SystemExit("PIZZABOT_API_URL must be a public HTTPS origin.")
if not all(ch.isalnum() or ch in "_-" for ch in SECRET) or len(SECRET) < 32:
    raise SystemExit("TELEGRAM_WEBHOOK_SECRET must be 32+ URL-safe characters.")

async def main():
    bot = Bot(BOT_TOKEN)
    try:
        info = await bot.set_webhook(
            url=f"{API_URL}/telegram/webhook",
            secret_token=SECRET,
            allowed_updates=["message", "callback_query", "pre_checkout_query"],
            drop_pending_updates=False,
        )
        print("TELEGRAM_WEBHOOK_CONFIGURED", bool(info))
        print("WEBHOOK_URL", f"{API_URL}/telegram/webhook")
        await configure_bot_commands(bot)
    finally:
        await bot.session.close()

asyncio.run(main())
