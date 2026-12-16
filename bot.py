import asyncio
import logging
import os
import sys

from aiogram import Bot, Dispatcher
from aiogram.types import ChatJoinRequest
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
CHANNEL_ID_RAW = os.getenv("CHANNEL_ID", "").strip()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("auto_accept_bot")


def load_channel_id() -> int:
    if not CHANNEL_ID_RAW:
        raise RuntimeError("Не задан CHANNEL_ID в файле .env")
    try:
        return int(CHANNEL_ID_RAW)
    except ValueError as exc:
        raise RuntimeError(
            "CHANNEL_ID должен быть числом, например -1001234567890"
        ) from exc


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в файле .env")

    channel_id = load_channel_id()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.chat_join_request()
    async def approve_all_requests(request: ChatJoinRequest) -> None:
        # Обрабатываем заявки только из одного настроенного канала.
        if request.chat.id != channel_id:
            return

        try:
            await request.approve()
            logger.info(
                "Заявка одобрена: user_id=%s, chat_id=%s",
                request.from_user.id,
                request.chat.id,
            )
        except Exception:
            logger.exception(
                "Не удалось одобрить заявку: user_id=%s, chat_id=%s",
                request.from_user.id,
                request.chat.id,
            )

    try:
        me = await bot.get_me()
        logger.info(
            "Бот @%s запущен. Канал для заявок: %s",
            me.username,
            channel_id,
        )
        await dp.start_polling(
            bot,
            allowed_updates=["chat_join_request"],
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (RuntimeError, ValueError) as error:
        logger.error("%s", error)
        raise SystemExit(1)
