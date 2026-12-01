# модели привычки
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Habit(Base):
    __tablename__ = "habits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    # сколько раз уже было "выполнил"
    completed_count = Column(Integer, nullable=False, default=0)
    # False = проработана / убрана из активного списка
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    marks = relationship(
        "HabitMark",
        back_populates="habit",
        cascade="all, delete-orphan",
    )


class HabitMark(Base):
    # это "копия" привычки в списке на конкретный день
    # (то что в ТЗ называется дублированием списка)
    #
    # is_completed:
    #   None  - день уже открыт, человек ещё не отметил
    #   True  - выполнил
    #   False - не выполнил

    __tablename__ = "habit_marks"
    __table_args__ = (
        UniqueConstraint("habit_id", "mark_date", name="unique_habit_mark_per_day"),
    )

    id = Column(Integer, primary_key=True, index=True)
    habit_id = Column(Integer, ForeignKey("habits.id"), nullable=False, index=True)
    mark_date = Column(Date, nullable=False, default=date.today)
    is_completed = Column(Boolean, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    habit = relationship("Habit", back_populates="marks")
