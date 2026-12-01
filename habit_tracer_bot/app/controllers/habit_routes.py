# эндпоинты привычек
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user
from app.config import HABIT_TARGET_DAYS
from app.database import create_database_session
from app.models.user import User
from app.services import habit_service

router = APIRouter(prefix="/habits", tags=["habits"])


class HabitCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


class HabitUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class HabitMarkRequest(BaseModel):
    is_completed: bool


class HabitResponse(BaseModel):
    id: int
    title: str
    description: str | None
    completed_count: int
    is_active: bool
    today_mark: bool | None = None
    target_days: int


def pack_habit(database_session, habit):
    # собираем ответ руками, так проще контролировать today_mark
    mark = habit_service.get_mark_for_today(database_session, habit.id)
    today_mark = None
    if mark is not None:
        today_mark = mark.is_completed

    return HabitResponse(
        id=habit.id,
        title=habit.title,
        description=habit.description,
        completed_count=habit.completed_count,
        is_active=habit.is_active,
        today_mark=today_mark,
        target_days=HABIT_TARGET_DAYS,
    )


@router.post("", response_model=HabitResponse)
def create_habit_endpoint(
    request_data: HabitCreateRequest,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    habit = habit_service.create_habit(
        database_session,
        current_user.id,
        request_data.title,
        request_data.description,
    )
    return pack_habit(database_session, habit)


@router.get("", response_model=list[HabitResponse])
def list_habits_endpoint(
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    rows = habit_service.get_active_habits_for_user(
        database_session, current_user.id
    )
    result = []
    i = 0
    while i < len(rows):
        result.append(pack_habit(database_session, rows[i]))
        i = i + 1
    return result


@router.put("/{habit_id}", response_model=HabitResponse)
def update_habit_endpoint(
    habit_id: int,
    request_data: HabitUpdateRequest,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    habit = habit_service.get_habit_by_id(
        database_session, habit_id, current_user.id
    )
    if habit is None:
        raise HTTPException(status_code=404, detail="Привычка не найдена")

    # если прислали пустой title после strip на сервисе - пусть сервис разрулит
    habit = habit_service.update_habit(
        database_session,
        habit,
        title=request_data.title,
        description=request_data.description,
    )
    return pack_habit(database_session, habit)


@router.delete("/{habit_id}")
def delete_habit_endpoint(
    habit_id: int,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    habit = habit_service.get_habit_by_id(
        database_session, habit_id, current_user.id
    )
    if habit is None:
        # специально другая формулировка, не копипаста везде одинаковая
        raise HTTPException(status_code=404, detail="Удалять нечего, id не найден")
    habit_service.delete_habit(database_session, habit)
    return {"detail": "ok, удалено"}


@router.post("/{habit_id}/mark", response_model=HabitResponse)
def mark_habit_endpoint(
    habit_id: int,
    request_data: HabitMarkRequest,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    habit = habit_service.get_habit_by_id(
        database_session, habit_id, current_user.id
    )
    if habit is None:
        raise HTTPException(status_code=404, detail="Привычка не найдена")
    if habit.is_active is False:
        # уже проработана / снята с активного списка
        raise HTTPException(
            status_code=400,
            detail="Эта привычка уже не активна, отмечать нечего",
        )

    habit = habit_service.mark_habit_for_today(
        database_session,
        habit,
        request_data.is_completed,
    )
    return pack_habit(database_session, habit)


@router.get("/{habit_id}", response_model=HabitResponse)
def get_habit_endpoint(
    habit_id: int,
    current_user: User = Depends(get_current_user),
    database_session: Session = Depends(create_database_session),
):
    habit = habit_service.get_habit_by_id(
        database_session, habit_id, current_user.id
    )
    if habit is None:
        raise HTTPException(status_code=404, detail="Нет такой привычки")
    if habit.is_active is False:
        raise HTTPException(status_code=404, detail="Привычка уже не в списке")
    return pack_habit(database_session, habit)
