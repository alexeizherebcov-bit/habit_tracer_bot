# auth: регистрация/логин по username, боту отдаём jwt
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import DEFAULT_REMINDER_HOUR, DEFAULT_REMINDER_MINUTE
from app.database import create_database_session
from app.models.user import User
from app.services.auth_service import (
    check_password,
    create_access_token,
    create_password_hash,
)

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    telegram_id: int
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=4)


class LoginRequest(BaseModel):
    telegram_id: int
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str


@router.post("/register", response_model=TokenResponse)
def register_user(
    request_data: RegisterRequest,
    database_session: Session = Depends(create_database_session),
):
    login_name = request_data.username.strip()
    if login_name == "":
        raise HTTPException(status_code=400, detail="Логин пустой")

    already = database_session.query(User).filter(User.username == login_name).first()
    if already is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Такой логин уже занят",
        )

    hour_value = DEFAULT_REMINDER_HOUR
    minute_value = DEFAULT_REMINDER_MINUTE
    if hour_value is None:
        hour_value = 21
    if minute_value is None:
        minute_value = 0

    new_user = User(
        username=login_name,
        telegram_id=request_data.telegram_id,
        password_hash=create_password_hash(request_data.password),
        reminder_hour=hour_value,
        reminder_minute=minute_value,
    )
    database_session.add(new_user)
    database_session.commit()
    database_session.refresh(new_user)

    token = create_access_token(new_user.id, new_user.telegram_id)
    return TokenResponse(
        access_token=token,
        user_id=new_user.id,
        username=new_user.username,
    )


@router.post("/login", response_model=TokenResponse)
def login_user(
    request_data: LoginRequest,
    database_session: Session = Depends(create_database_session),
):
    login_name = request_data.username.strip()
    bad_login_text = "Неверный логин или пароль"

    user = database_session.query(User).filter(User.username == login_name).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=bad_login_text,
        )

    if check_password(request_data.password, user.password_hash) == False:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=bad_login_text,
        )

    # привязываем аккаунт к текущему telegram (откуда зашли)
    user.telegram_id = request_data.telegram_id
    database_session.add(user)
    database_session.commit()
    database_session.refresh(user)

    token = create_access_token(user.id, user.telegram_id)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
    )
