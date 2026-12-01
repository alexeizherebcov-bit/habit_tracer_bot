# точка входа телеграм-бота
import time

import requests
import telebot

from app.views.handlers import register_handlers
from app.views.keyboards import setup_bot_commands
from app.config import API_BASE_URL, TELEGRAM_BOT_TOKEN


def wait_until_api_ready():
    if API_BASE_URL is None:
        base = ""
    else:
        base = API_BASE_URL.rstrip("/")

    tries = 0
    while tries < 60:
        try:
            resp = requests.get(base + "/health", timeout=3)
            if resp.status_code == 200:
                print("backend поднялся")
                return
        except Exception:
            pass
        print("жду backend...")
        time.sleep(2)
        tries = tries + 1

    print("backend молчит, но бота всё равно запущу")


def run_bot():
    token = TELEGRAM_BOT_TOKEN
    if token is None or token == "" or token.startswith("put_your"):
        raise RuntimeError("В .env нет нормального TELEGRAM_BOT_TOKEN")

    wait_until_api_ready()

    bot = telebot.TeleBot(token)

    try:
        setup_bot_commands(bot)
        print("команды бота выставлены")
    except Exception as err:
        print("не смог set_my_commands:", err)

    register_handlers(bot)
    print("бот слушает апдейты")

    while True:
        try:
            bot.infinity_polling(timeout=60, long_polling_timeout=60)
        except Exception as err:
            print("polling упал:", err)
            time.sleep(5)


if __name__ == "__main__":
    run_bot()
