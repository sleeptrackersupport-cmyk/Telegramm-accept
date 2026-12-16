import asyncio
import logging
import os
import sys
import time

from aiogram import Bot, Dispatcher
from aiogram.types import ChatJoinRequest
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("auto_accept_bot")

RESTART_DELAY_SECONDS = 5
MAX_RESTART_DELAY_SECONDS = 60
STABLE_RUNTIME_SECONDS = 300


async def run_once() -> None:
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    @dp.chat_join_request()
    async def approve_all_requests(request: ChatJoinRequest) -> None:
        try:
            await request.approve()
            logger.info(
                "Заявка одобрена: user_id=%s, chat_id=%s, chat_title=%s",
                request.from_user.id,
                request.chat.id,
                request.chat.title,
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
            "Бот @%s запущен. Автопринятие заявок включено для всех чатов, "
            "где бот получает заявки.",
            me.username,
        )
        await dp.start_polling(
            bot,
            allowed_updates=["chat_join_request"],
        )
    finally:
        await bot.session.close()


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в переменных окружения")

    restart_delay = RESTART_DELAY_SECONDS

    while True:
        started_at = time.monotonic()
        try:
            await run_once()
            logger.warning("Polling завершился. Перезапускаю бота.")
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception(
                "Бот аварийно остановился. Повторный запуск через %s сек.",
                restart_delay,
            )

        if time.monotonic() - started_at >= STABLE_RUNTIME_SECONDS:
            restart_delay = RESTART_DELAY_SECONDS

        await asyncio.sleep(restart_delay)
        restart_delay = min(restart_delay * 2, MAX_RESTART_DELAY_SECONDS)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except RuntimeError as error:
        logger.error("%s", error)
        raise SystemExit(1)
