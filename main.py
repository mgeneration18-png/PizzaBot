import asyncio

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, BotCommandScopeChat

from app.config import ADMIN_ID, BOT_TOKEN
from app.database.db import create_tables
from app.database.queries import add_initial_menu
from app.handlers.start import router as start_router
from app.handlers.menu import router as menu_router
from app.handlers.cart import router as cart_router
from app.handlers.orders import router as orders_router
from app.handlers.contacts import router as contacts_router
from app.handlers.manager import router as manager_router
from app.handlers.admin_panel import router as admin_router


def build_dispatcher() -> Dispatcher:
    """Build the shared dispatcher for polling and webhook deployments."""
    dp = Dispatcher()
    dp.include_router(admin_router)
    dp.include_router(start_router)
    dp.include_router(menu_router)
    dp.include_router(cart_router)
    dp.include_router(orders_router)
    dp.include_router(contacts_router)
    dp.include_router(manager_router)
    return dp


async def configure_bot_commands(bot: Bot) -> None:
    public_commands = [
        BotCommand(command="start", description="Открыть PizzaBot / Ilovani ochish"),
    ]
    await bot.set_my_commands(public_commands)
    if ADMIN_ID:
        await bot.set_my_commands(
            public_commands + [BotCommand(command="admin", description="Открыть админ-панель")],
            scope=BotCommandScopeChat(chat_id=ADMIN_ID),
        )


async def main():
    """Run the long-polling bot for local development."""
    bot = Bot(token=BOT_TOKEN)
    dp = build_dispatcher()
    await configure_bot_commands(bot)
    await create_tables()
    await add_initial_menu()
    print("PizzaBot запущен!")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
