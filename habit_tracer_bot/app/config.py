# читаем переменные из .env
# если переменной нет - будет None, ничего сам не подставляю
import os

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
SECRET_KEY = os.getenv("SECRET_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_BASE_URL = os.getenv("API_BASE_URL")
SERVICE_TOKEN = os.getenv("SERVICE_TOKEN")

_raw_days = os.getenv("HABIT_TARGET_DAYS")
if _raw_days is None:
    HABIT_TARGET_DAYS = None
else:
    HABIT_TARGET_DAYS = int(_raw_days)

_raw_hour = os.getenv("DEFAULT_REMINDER_HOUR")
if _raw_hour is None:
    DEFAULT_REMINDER_HOUR = None
else:
    DEFAULT_REMINDER_HOUR = int(_raw_hour)

_raw_minute = os.getenv("DEFAULT_REMINDER_MINUTE")
if _raw_minute is None:
    DEFAULT_REMINDER_MINUTE = None
else:
    DEFAULT_REMINDER_MINUTE = int(_raw_minute)

# это не из .env, просто сколько часов живёт jwt
TOKEN_EXPIRE_HOURS = 24 * 7
