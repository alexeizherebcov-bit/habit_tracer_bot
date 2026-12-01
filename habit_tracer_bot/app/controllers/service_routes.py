# служебные ручки для notifier (не для пользователя из телеги)
from datetime import date

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import SERVICE_TOKEN
from app.database import create_database_session
from app.services.carryover_service import (
    carry_over_habits_for_new_day,
    find_users_without_marks_for_today,
)

router = APIRouter(prefix="/service", tags=["service"])


def check_service_access(x_service_token: str | None = Header(default=None)):
    # notifier ходит с токеном из .env, с телеги сюда не пускаем
    if SERVICE_TOKEN is None or SERVICE_TOKEN == "":
        raise HTTPException(status_code=500, detail="SERVICE_TOKEN не задан в .env")
    if x_service_token != SERVICE_TOKEN:
        raise HTTPException(status_code=401, detail="Нет доступа к service API")
    return True


@router.post("/carry-over")
def run_carry_over_endpoint(
    database_session: Session = Depends(create_database_session),
    _ok: bool = Depends(check_service_access),
):
    # ночной перенос / чистка проработанных
    info = carry_over_habits_for_new_day(database_session)
    return info


@router.get("/pending-reminders")
def get_pending_reminders_endpoint(
    hour: int | None = None,
    minute: int | None = None,
    database_session: Session = Depends(create_database_session),
    _ok: bool = Depends(check_service_access),
):
    # если передали hour+minute - фильтруем только тех,
    # у кого reminder на это время
    pending = find_users_without_marks_for_today(database_session)
    reminders = []

    for item in pending:
        user = item["user"]

        if hour is not None and minute is not None:
            if user.reminder_hour != hour:
                continue
            if user.reminder_minute != minute:
                continue

        habits_data = []
        for habit in item["habits"]:
            habits_data.append(
                {
                    "id": habit.id,
                    "title": habit.title,
                    "completed_count": habit.completed_count,
                }
            )

        reminders.append(
            {
                "telegram_id": user.telegram_id,
                "user_id": user.id,
                "habits": habits_data,
            }
        )

    return {
        "date": str(date.today()),
        "reminders": reminders,
    }
