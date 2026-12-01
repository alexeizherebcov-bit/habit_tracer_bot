# пользователь бота
from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    # логин аккаунта (уникальный) - можно несколько аккаунтов с одного telegram
    username = Column(String(100), unique=True, nullable=False, index=True)
    # куда слать сообщения сейчас (не уникальный)
    telegram_id = Column(BigInteger, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    reminder_hour = Column(Integer, nullable=False, default=21)
    reminder_minute = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
