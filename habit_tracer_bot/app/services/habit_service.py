# логика привычек
from datetime import date

from app.config import HABIT_TARGET_DAYS
from app.models.habit import Habit, HabitMark


def create_habit(database_session, user_id, title, description=None):
    clean_title = title.strip()
    habit = Habit(
        user_id=user_id,
        title=clean_title,
        description=description,
        completed_count=0,
        is_active=True,
    )
    database_session.add(habit)
    database_session.commit()
    database_session.refresh(habit)

    # по ТЗ список на день - поэтому сразу делаем запись на сегодня без отметки
    day_row = HabitMark(
        habit_id=habit.id,
        mark_date=date.today(),
        is_completed=None,
    )
    database_session.add(day_row)
    database_session.commit()
    return habit


def get_active_habits_for_user(database_session, user_id):
    # только то что ещё не "проработано" (is_active)
    rows = database_session.query(Habit).filter(
        Habit.user_id == user_id,
        Habit.is_active == True,  # noqa: E712
    ).order_by(Habit.id).all()
    return rows


def get_habit_by_id(database_session, habit_id, user_id):
    # user_id обязательно, чтобы чужие привычки не трогать
    row = database_session.query(Habit).filter(
        Habit.id == habit_id,
        Habit.user_id == user_id,
    ).first()
    return row


def update_habit(database_session, habit, title=None, description=None):
    if title is not None:
        habit.title = title.strip()
    if description is not None:
        cleaned = description.strip()
        if cleaned == "":
            habit.description = None
        else:
            habit.description = cleaned
    database_session.commit()
    database_session.refresh(habit)
    return habit


def delete_habit(database_session, habit):
    database_session.delete(habit)
    database_session.commit()


def get_mark_for_today(database_session, habit_id, mark_date=None):
    if mark_date is None:
        mark_date = date.today()
    row = database_session.query(HabitMark).filter(
        HabitMark.habit_id == habit_id,
        HabitMark.mark_date == mark_date,
    ).first()
    return row


def mark_habit_for_today(database_session, habit, is_completed, mark_date=None):
    """Ставим отметку за день.

    Важный момент: человек может сначала нажать "сделал", потом передумать
    на "не сделал". Тогда completed_count надо откатить, иначе цель в 21 день
    накрутится неправильно.
    """
    if mark_date is None:
        mark_date = date.today()

    if HABIT_TARGET_DAYS is None:
        # без настройки из .env не понимаем когда считать привычку проработанной
        raise ValueError("HABIT_TARGET_DAYS не задан в .env")

    existing = get_mark_for_today(database_session, habit.id, mark_date)

    if existing is not None:
        old_value = existing.is_completed
        existing.is_completed = is_completed

        if old_value is True and is_completed is False:
            if habit.completed_count > 0:
                habit.completed_count = habit.completed_count - 1
        elif old_value is not True and is_completed is True:
            # было False/None, стало True
            habit.completed_count = habit.completed_count + 1
    else:
        # на всякий если carry-over ещё не создал строку на день
        fresh = HabitMark(
            habit_id=habit.id,
            mark_date=mark_date,
            is_completed=is_completed,
        )
        database_session.add(fresh)
        if is_completed is True:
            habit.completed_count = habit.completed_count + 1

    # в ТЗ: после нужного числа выполнений привычка уходит из списка
    if habit.completed_count >= HABIT_TARGET_DAYS:
        habit.is_active = False

    database_session.commit()
    database_session.refresh(habit)
    return habit
