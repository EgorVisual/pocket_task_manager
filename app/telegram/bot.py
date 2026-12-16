from aiogram import Bot, Dispatcher

from core.config import SETTINGS
from telegram.router import router
import telegram.handlers  # noqa: F401


def build_bot() -> Bot:
    token = SETTINGS.telegram_bot_token
    if token is None:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не задан")
    return Bot(token=token.get_secret_value())


def build_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher
