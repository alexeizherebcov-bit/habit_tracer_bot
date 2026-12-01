# профиль юзера и время напоминания
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user
from app.database import create_database_session
from app.models.user import User

router = APIRouter(prefix="/users", tags=["users"])


class ReminderSettingsRequest(BaseModel):
    reminder_hour: int = Field(ge=0, le=23)
    reminder_minute: int = Field(ge=0, le=59)


class UserResponse(BaseModel):
    id: int
    telegram_id: int
    username: str
    reminder_hour: int
    reminder_minute: int


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return UserResponse(
        id=current_user.id,
        telegram_id=current_user.telegram_id,
        username=current_user.username,
        reminder_hour=current_user.reminder_hour,
        reminder_minute=current_user.reminder_minute,
    )


@router.put("/me/reminder", response_model=UserResponse)
def update_reminder_settings(
    request_data: ReminderSettingsRequest,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    # pydantic уже проверил диапазоны, но на всякий ещё раз
    if request_data.reminder_hour < 0 or request_data.reminder_hour > 23:
        raise HTTPException(status_code=400, detail="Час должен быть 0..23")
    if request_data.reminder_minute < 0 or request_data.reminder_minute > 59:
        raise HTTPException(status_code=400, detail="Минуты должны быть 0..59")

    current_user.reminder_hour = request_data.reminder_hour
    current_user.reminder_minute = request_data.reminder_minute
    database_session.add(current_user)
    database_session.commit()
    database_session.refresh(current_user)

    return UserResponse(
        id=current_user.id,
        telegram_id=current_user.telegram_id,
        username=current_user.username,
        reminder_hour=current_user.reminder_hour,
        reminder_minute=current_user.reminder_minute,
    )
