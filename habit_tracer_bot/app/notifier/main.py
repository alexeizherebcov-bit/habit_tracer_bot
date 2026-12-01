# сервисный скрипт оповещений из ТЗ
# работает отдельно от бота, крутится в фоне через APScheduler
import time
from datetime import datetime

import requests
import telebot
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import (
    API_BASE_URL,
    DEFAULT_REMINDER_HOUR,
    DEFAULT_REMINDER_MINUTE,
    SERVICE_TOKEN,
    TELEGRAM_BOT_TOKEN,
)
from app.views.keyboards import kb_reminder_marks


def get_api_url():
    if API_BASE_URL is None:
        return ""
    return API_BASE_URL.rstrip("/")


def service_headers():
    return {"X-Service-Token": SERVICE_TOKEN or ""}


def wait_until_api_ready():
    # в docker api поднимается не сразу, поэтому ждём
    url = get_api_url()
    tries = 0
    while tries < 60:
        try:
            resp = requests.get(url + "/health", timeout=3)
            if resp.status_code == 200:
                print("api ок, продолжаем")
                return
        except Exception:
            pass
        print("api ещё не готов...")
        time.sleep(2)
        tries = tries + 1
    print("устали ждать api, стартуем как есть")


def send_reminders():
    # раз в минуту: если у юзера сейчас его reminder_hour:minute
    # и есть неотмеченные привычки - шлём сообщение с кнопками фиксации
    now = datetime.now()
    url = get_api_url()
    bot_token = TELEGRAM_BOT_TOKEN

    if bot_token is None or bot_token == "" or bot_token.startswith("put_your"):
        print("нет TELEGRAM_BOT_TOKEN, пропускаю рассылку")
        return

    try:
        resp = requests.get(
            url + "/service/pending-reminders",
            params={"hour": now.hour, "minute": now.minute},
            headers=service_headers(),
            timeout=30,
        )
    except Exception as err:
        print("не достучался до pending-reminders:", err)
        return

    if resp.status_code != 200:
        print("pending-reminders вернул", resp.status_code, resp.text)
        return

    data = resp.json()
    reminder_list = data.get("reminders", [])
    if len(reminder_list) == 0:
        return

    bot = telebot.TeleBot(bot_token)
    for row in reminder_list:
        text = "Напоминание! Отметь привычки на сегодня:\n"
        for habit in row["habits"]:
            text += (
                "- "
                + habit["title"]
                + " ("
                + str(habit["completed_count"])
                + " раз уже сделано)\n"
            )
        text += "\nЖми кнопки ниже - это фиксация выполнения."
        try:
            bot.send_message(
                row["telegram_id"],
                text,
                reply_markup=kb_reminder_marks(row["habits"]),
            )
        except Exception as err:
            # человек мог заблокировать бота и т.п.
            print("не отправилось", row["telegram_id"], err)


def run_daily_carry_over():
    # около полуночи дергаем перенос списка на новый день
    url = get_api_url()
    try:
        resp = requests.post(
            url + "/service/carry-over",
            headers=service_headers(),
            timeout=30,
        )
        print("перенос дня:", resp.status_code, resp.text)
    except Exception as err:
        print("перенос дня упал:", err)


def run_notifier():
    wait_until_api_ready()

    scheduler = BackgroundScheduler()
    # каждую минуту проверка "не пора ли напомнить"
    scheduler.add_job(send_reminders, "interval", minutes=1, id="remind_job")
    # в 00:05 дублируем списки
    scheduler.add_job(run_daily_carry_over, "cron", hour=0, minute=5, id="carry_job")
    scheduler.start()

    print(
        "notifier жив, дефолтное время из .env = "
        + str(DEFAULT_REMINDER_HOUR)
        + ":"
        + str(DEFAULT_REMINDER_MINUTE)
    )

    # просто держим процесс
    while True:
        try:
            time.sleep(30)
        except KeyboardInterrupt:
            scheduler.shutdown()
            break


if __name__ == "__main__":
    run_notifier()
